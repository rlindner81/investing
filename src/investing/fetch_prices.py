#!/usr/bin/env python3
"""
fetch_prices.py — Download OHLCV price data via yfinance.

Daily data is stored under prices/daily/<TICKER>.csv with a plain Date index.
Hourly data is stored under prices/hourly/<TICKER>.csv with a UTC Datetime index.
Hourly includes pre- and post-market bars (volume is 0 outside regular session —
a Yahoo Finance limitation). History depth is ~2-3 years for hourly.

On first run the full history from START_DATE_DAILY / START_DATE_HOURLY is fetched. On subsequent runs
the missing tail is appended — unless a split occurred since the last stored
date, in which case the full file is re-downloaded so prices stay consistent.

Usage:
  uv run fetch-prices                   # both daily and hourly, all tickers from TICKERS.yml
  uv run fetch-prices --daily           # daily only
  uv run fetch-prices --hourly          # hourly only
  uv run fetch-prices SPY QQQ           # both, specific tickers
  uv run fetch-prices --hourly SPY QQQ  # hourly only, specific tickers

Naming a tracked stock also fetches its benchmarks (from TICKERS.yml), so a
subsequent `check-price <stock>` finds every file it needs already present.
"""

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf
from yfinance.exceptions import YFException, YFRateLimitError

from investing.lib import REPO_ROOT, get_logger, load_tickers_config, setup_logging

log = get_logger(__name__)

START_DATE_DAILY  = date(2000, 1, 1)
START_DATE_HOURLY = date(2024, 1, 1)


def expand_with_benchmarks(tickers: list[str]) -> list[str]:
    """For any requested ticker that is a known stock, append its benchmarks so
    a later `check-price <ticker>` finds every file it needs already fetched.
    Order-preserving and de-duplicated; benchmarks follow their stock."""
    benchmarks = {
        s["symbol"]: s.get("benchmarks", []) for s in load_tickers_config().get("stocks", [])
    }
    result: list[str] = []
    for t in tickers:
        for sym in [t, *benchmarks.get(t, [])]:
            if sym not in result:
                result.append(sym)
    return result


def load_last_date(path: Path, index_col: str) -> date | None:
    """Return the date of the last stored row, regardless of whether the index
    is a plain date or a full UTC datetime string."""
    if not path.exists():
        return None
    with path.open() as f:
        last = None
        for row in csv.DictReader(f):
            last = row[index_col]
    return date.fromisoformat(last[:10]) if last else None


def splits_since(ticker: str, since: date) -> list[date]:
    try:
        s = yf.Ticker(ticker).splits
        if s is None or s.empty:
            return []
        return [d for d in s.index.date if d > since]
    except YFRateLimitError:
        log.warning("%s: split check unavailable (yfinance rate limited)", ticker)
    except YFException as e:
        log.warning("%s: split check unavailable (%s: %s)", ticker, type(e).__name__, e)
    except Exception:
        log.error("%s: unexpected error checking splits", ticker, exc_info=True)
    return []


def _same_tail(old_tail: pd.DataFrame, fresh_tail: pd.DataFrame) -> bool:
    """True when the stored tail (every row from the boundary day onward) is
    identical to the freshly-fetched one, compared at the 6-significant-digit
    precision the CSV is written with (so we don't rewrite over floating-point
    noise). Compares the WHOLE tail, not just the first row: an hourly file pulled
    mid-session keeps its early bars final while later bars are missing/partial, so
    the first (09:30) bar matching is not enough — we must also catch new intraday
    bars and healed later bars on the same day. Different length ⇒ not same."""
    if old_tail.empty or fresh_tail.empty:
        return False
    if len(old_tail) != len(fresh_tail):
        return False

    def fmt(v: float) -> str:
        return f"{float(v):.6g}"

    cols = ["Open", "High", "Low", "Close", "Volume"]
    for (_, old), (_, new) in zip(old_tail.iterrows(), fresh_tail.iterrows()):
        if any(fmt(old[c]) != fmt(new[c]) for c in cols):
            return False
    return True


def _raw_download(ticker: str, start: date, *, interval: str, prepost: bool) -> pd.DataFrame:
    """One yfinance call, columns normalized, index localized — but WITHOUT the
    NaN-close drop. Returns the frame as Yahoo served it (may carry a trailing
    partial bar with NaN OHLC), so callers can distinguish "dropped a bad bar"
    from "no such bar"."""
    df = yf.download(
        ticker,
        start=start.isoformat(),
        interval=interval,
        auto_adjust=True,
        prepost=prepost,
        progress=False,
    )
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = (
            df.columns.droplevel("Ticker")
            if "Ticker" in df.columns.names
            else df.columns.droplevel(-1)
        )
    df = df[["Open", "High", "Low", "Close", "Volume"]]
    if prepost:
        if df.index.tz is None:
            df.index = df.index.tz_localize("UTC")
        else:
            df.index = df.index.tz_convert("UTC")
        df.index.name = "Datetime"
    else:
        df.index = df.index.date
        df.index.name = "Date"
    return df


def download(ticker: str, start: date, *, interval: str, prepost: bool) -> pd.DataFrame:
    df = _raw_download(ticker, start, interval=interval, prepost=prepost)
    if df.empty:
        return df

    # Drop bars with no usable price. For the current/most-recent session Yahoo can
    # return a placeholder row with NaN OHLC but a non-zero Volume (a partial or
    # pre-market artifact). Written out with float_format it becomes an empty-close
    # line (e.g. "2026-07-24,,,,,17942637") that has no valid price and crashes
    # downstream readers (check-reaction's load_prices). A row without a Close is
    # not a real bar, so drop any where Close is NaN before it can be persisted.
    kept = df[df["Close"].notna()]

    # Daily quirk: Yahoo serves the last daily bar as NaN-close in a RANGED request
    # (start before that day) but FINALIZED in a tight request (start == that day).
    # So a trailing daily bar just dropped above isn't a real gap — it's Yahoo not
    # finalizing it in this range. Re-probe each dropped trailing date on its own,
    # and splice back any that come through clean. (Intraday NaN-volume bars are a
    # genuinely different case, so this heals daily only.)
    if not prepost:
        dropped_tail = [d for d in df.index[df["Close"].isna()]
                        if not kept.empty and d > kept.index[-1]]
        recovered = []
        for d in dropped_tail:
            one = _raw_download(ticker, d, interval=interval, prepost=prepost)
            if not one.empty:
                one = one[(one.index == d) & one["Close"].notna()]
                if not one.empty:
                    recovered.append(one)
        if recovered:
            kept = pd.concat([kept, *recovered])
            kept = kept[~kept.index.duplicated(keep="last")].sort_index()

    return kept


def fetch_live_price(ticker: str) -> float | None:
    """Return the current market price via yfinance fast_info (not saved to disk)."""
    try:
        price = yf.Ticker(ticker).fast_info.last_price
        return float(price) if price else None
    except YFRateLimitError:
        log.warning("%s: live price unavailable (yfinance rate limited)", ticker)
    except YFException as e:
        log.warning("%s: live price unavailable (%s: %s)", ticker, type(e).__name__, e)
    except Exception:
        log.error("%s: unexpected error fetching live price", ticker, exc_info=True)
    return None


def fetch_iv(ticker: str, price: float) -> float | None:
    """Return the ATM annualized IV for ticker from the nearest options expiry.

    Returns None when the ticker legitimately has no usable ATM quote (no
    options, no expiry far enough out, no strike quoted on both sides). Those
    are silent. Anything else is logged rather than swallowed — a silent None
    here is indistinguishable from a real outage or an upstream schema change.
    """
    try:
        t = yf.Ticker(ticker)
        exps = t.options
        if not exps:
            return None
        today_d = date.today()
        exp_dates = [date.fromisoformat(e) for e in exps]
        future = [e for e in exp_dates if (e - today_d).days >= 3]
        if not future:
            return None
        exp = min(future, key=lambda e: abs((e - today_d).days - 7))
        chain = t.option_chain(exp.isoformat())
        calls, puts = chain.calls, chain.puts
        # Pick the ATM strike among those quoted on BOTH sides. Thinly traded
        # names have asymmetric chains, and a nearest-call strike missing from
        # the puts would otherwise yield no IV at all.
        shared = set(calls["strike"]) & set(puts["strike"])
        if not shared:
            return None
        atm = min(shared, key=lambda s: abs(s - price))
        c_iv = calls.loc[calls["strike"] == atm, "impliedVolatility"].values
        p_iv = puts.loc[puts["strike"] == atm, "impliedVolatility"].values
        if len(c_iv) and len(p_iv):
            return (c_iv[0] + p_iv[0]) / 2
        return None
    except YFRateLimitError:
        # Expected when sweeping many tickers; transient.
        log.warning("%s: IV unavailable (yfinance rate limited)", ticker)
    except YFException as e:
        # Ticker/data problems upstream — known and benign, but worth naming.
        log.warning("%s: IV unavailable (%s: %s)", ticker, type(e).__name__, e)
    except Exception:
        # Unknown: a bug here or a yfinance schema change. Say so loudly.
        log.error("%s: unexpected error computing IV", ticker, exc_info=True)
    return None


def fetch_short_interest(ticker: str) -> dict | None:
    """Return the latest short-interest snapshot for ticker, or None.

    Yahoo carries only the most recent semi-monthly FINRA settlement plus the
    prior one — there is no history here, so this is a point-in-time reading and
    `as_of` (the settlement date, NOT today) is what dates it. Published with a
    lag of roughly a week to ten days after settlement.

    Keys: pct_float, shares_short, prior_shares_short, days_to_cover, as_of.
    `pct_float` is a fraction (0.32 = 32%) and may be None even when
    `shares_short` is present — some tickers report no float, so it falls back to
    shares_short/floatShares and stays None if that isn't available either.
    ETFs and thinly-covered OTC names carry no short data at all → None.
    """
    try:
        info = yf.Ticker(ticker).info
        shares_short = info.get("sharesShort")
        if not shares_short:
            return None

        pct_float = info.get("shortPercentOfFloat")
        if pct_float is None:
            # Yahoo omits the ratio for some names but still serves both legs.
            float_shares = info.get("floatShares")
            if float_shares:
                pct_float = shares_short / float_shares

        as_of = info.get("dateShortInterest")
        return {
            "pct_float": pct_float,
            "shares_short": shares_short,
            "prior_shares_short": info.get("sharesShortPriorMonth"),
            "days_to_cover": info.get("shortRatio"),
            # Yahoo sets this epoch at UTC midnight on the settlement date; parsing
            # it in local time lands a day early west of UTC.
            "as_of": datetime.fromtimestamp(as_of, timezone.utc).date() if as_of else None,
        }
    except YFRateLimitError:
        log.warning("%s: short interest unavailable (yfinance rate limited)", ticker)
    except YFException as e:
        log.warning("%s: short interest unavailable (%s: %s)", ticker, type(e).__name__, e)
    except Exception:
        log.error("%s: unexpected error fetching short interest", ticker, exc_info=True)
    return None


def fetch_ticker(ticker: str, *, prices_dir: Path, interval: str, prepost: bool, quiet: bool = False) -> None:
    path = prices_dir / f"{ticker}.csv"
    index_col = "Datetime" if prepost else "Date"
    start_date = START_DATE_HOURLY if prepost else START_DATE_DAILY
    last = load_last_date(path, index_col)

    if last is not None:
        # Re-fetch FROM the last stored day (inclusive), not the day after. The
        # boundary row may have been written from a partial/live bar (e.g. a
        # mid-session Monday pull → truncated volume and a non-final close); by
        # re-downloading it we heal that stale bar once the session has closed.
        fetch_start = last

        split_dates = splits_since(ticker, last)
        if split_dates:
            if not quiet:
                print(f"  {ticker}: split(s) detected on {split_dates} — full re-download")
            df = download(ticker, start_date, interval=interval, prepost=prepost)
            if df.empty:
                if not quiet:
                    print(f"  {ticker}: no data returned")
                return
            df.to_csv(path, float_format="%.6g")
            if not quiet:
                print(f"  {ticker}: rewrote {len(df)} rows → {path.relative_to(REPO_ROOT)}")
            return
    else:
        fetch_start = start_date
        if prepost:
            # Yahoo Finance caps hourly history at 730 days
            earliest = date.today() - timedelta(days=729)
            fetch_start = max(fetch_start, earliest)

    fresh = download(ticker, fetch_start, interval=interval, prepost=prepost)
    if fresh.empty:
        if not quiet:
            print(f"  {ticker}: no new data ({last})" if last else f"  {ticker}: no data returned")
        return

    fresh = fresh[~fresh.index.duplicated(keep="last")]

    if last is not None:
        # Splice: keep on-disk rows strictly before the boundary, then take the
        # freshly-fetched rows (boundary + any new days). This overwrites the
        # boundary row rather than appending a duplicate, so a stale partial bar
        # is corrected in place.
        existing = pd.read_csv(path, index_col=index_col)
        existing_dates = pd.to_datetime(pd.Series(existing.index)).dt.date.to_numpy()
        head = existing[existing_dates < last]

        fresh_dates = pd.to_datetime(pd.Series(fresh.index)).dt.date.to_numpy()
        tail = fresh[fresh_dates >= last]
        if tail.empty:
            if not quiet:
                print(f"  {ticker}: already up to date ({last})")
            return

        # No-op guard: if the refreshed tail (boundary day onward) is identical to
        # what's on disk — same rows and rounded values — don't rewrite the file.
        # Comparing the whole tail (not just the boundary row) is what catches a
        # mid-session hourly pull that later gained bars on the same day.
        old_tail = existing[existing_dates >= last]
        if _same_tail(old_tail, tail):
            if not quiet:
                print(f"  {ticker}: already up to date ({last})")
            return

        n_new = int((fresh_dates > last).sum())
        tail_grew = len(tail) > len(old_tail)
        combined = pd.concat([head, tail])
        combined.index.name = index_col
        combined.to_csv(path, float_format="%.6g")
        healed = " (healed boundary/tail)" if not tail_grew else ""
        if not quiet:
            print(f"  {ticker}: refreshed {last}{healed}, +{n_new} new → {path.relative_to(REPO_ROOT)}")
        return

    fresh.to_csv(path, mode="w", header=True, float_format="%.6g")
    if not quiet:
        print(f"  {ticker}: wrote {len(fresh)} rows → {path.relative_to(REPO_ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch OHLCV price data.")
    parser.add_argument("tickers", nargs="+", help="Tickers to fetch")
    parser.add_argument("--daily", action="store_true", help="Fetch daily candles only")
    parser.add_argument("--hourly", action="store_true", help="Fetch hourly candles only")
    parser.add_argument("-v", "--verbose", action="store_true",
                         help="Verbose logging (show debug detail and tracebacks)")
    args = parser.parse_args()
    setup_logging(args.verbose)

    tickers = expand_with_benchmarks([t.upper() for t in args.tickers])

    modes = []
    if not args.daily and not args.hourly:
        modes = [("daily", "1d", False), ("hourly", "1h", True)]
    elif args.daily:
        modes = [("daily", "1d", False)]
    else:
        modes = [("hourly", "1h", True)]

    for name, interval, prepost in modes:
        prices_dir = REPO_ROOT / "prices" / name
        prices_dir.mkdir(parents=True, exist_ok=True)
        for ticker in tickers:
            fetch_ticker(ticker, prices_dir=prices_dir, interval=interval, prepost=prepost)


if __name__ == "__main__":
    main()
