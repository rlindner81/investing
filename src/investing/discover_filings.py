#!/usr/bin/env python3
"""
discover_filings.py — Auto-discover a ticker's past quarterly SEC filings.

Where `fetch_report` needs a hand-built `SOURCES.yml` (one entry per quarter,
with the announcement date and quarter label filled in by hand), this script
*generates* that file: it resolves the CIK, enumerates every 10-Q / 10-K in a
date window from EDGAR's submissions feed, derives the fiscal quarter label from
each filing's period-end and the company's fiscal-year-end, writes the merged
`SOURCES.yml`, and then downloads each report via the existing pipeline.

The raw statement markdown is produced automatically; transcribing the numbers
into `FINANCIALS.yml` is still a manual step (per CLAUDE.md).

Usage:
  uv run discover-filings ABNB                 # last 3 fiscal years
  uv run discover-filings ABNB --years 5       # last 5 fiscal years
  uv run discover-filings ABNB --since 2023-01-01
  uv run discover-filings ABNB --no-download   # only write SOURCES.yml

Output: <TICKER>/SOURCES.yml  +  <TICKER>/quarters/<date>_<quarter>-report.md
"""

import argparse
import sys
import time
from datetime import datetime

from dateutil.relativedelta import relativedelta

from investing.lib import REPO_ROOT, load_sources, get_logger, setup_logging

log = get_logger(__name__)
from investing.fetch_sources import (
    EDGAR_ARCHIVE,
    EDGAR_DATA,
    REQUEST_DELAY,
    download,
    fetch_json,
    get_or_resolve_cik,
    save_sources,
)

QUARTERLY_FORMS = {"10-Q", "10-K", "20-F"}


# ---------------------------------------------------------------------------
# Fiscal-quarter labelling
# ---------------------------------------------------------------------------

def fiscal_label(period_end: str, fiscal_year_end: str) -> tuple[int, str, str]:
    """Map a period-end date to (quarter_number, fy_year_label, quarter_id).

    `fiscal_year_end` is EDGAR's MMDD string (e.g. "1231", "0630").
    Returns e.g. (3, "2025", "q3-2025") for calendar filers, or
    (1, "2026", "q1-fy2026") when the fiscal year is off-calendar.
    """
    pe = datetime.strptime(period_end, "%Y-%m-%d")
    fye_month = int(fiscal_year_end[:2]) if fiscal_year_end else 12

    # Quarters since the start of the fiscal year (Q after fye is Q1).
    qnum = ((pe.month - fye_month - 1) % 12) // 3 + 1

    # Fiscal-year label = the calendar year in which the fiscal year ends.
    fy_year = pe.year if pe.month <= fye_month else pe.year + 1

    calendar_aligned = fye_month == 12
    qid = f"q{qnum}-{fy_year}" if calendar_aligned else f"q{qnum}-fy{fy_year}"
    return qnum, str(fy_year), qid


# ---------------------------------------------------------------------------
# Filing enumeration
# ---------------------------------------------------------------------------

def enumerate_filings(cik: str, since: datetime) -> list[dict]:
    """Return quarterly/annual filings on/after `since`, newest first."""
    url = f"{EDGAR_DATA}/submissions/CIK{cik}.json"
    time.sleep(REQUEST_DELAY)
    data = fetch_json(url)
    if not data:
        return []

    fiscal_year_end = data.get("fiscalYearEnd", "1231")
    print(f"  Fiscal year end: {fiscal_year_end}")

    blocks = [data.get("filings", {}).get("recent", {})]
    # Older filings live in separate files; pull them only if the window
    # reaches past what "recent" covers.
    for older in data.get("filings", {}).get("files", []):
        recent_dates = blocks[0].get("filingDate") or []
        oldest_recent = recent_dates[-1] if recent_dates else ""
        if oldest_recent and oldest_recent < since.strftime("%Y-%m-%d"):
            break
        time.sleep(REQUEST_DELAY)
        older_data = fetch_json(f"{EDGAR_DATA}/submissions/{older['name']}")
        if older_data:
            blocks.append(older_data)

    out: list[dict] = []
    for block in blocks:
        forms = block.get("form", [])
        accessions = block.get("accessionNumber", [])
        filing_dates = block.get("filingDate", [])
        report_dates = block.get("reportDate", [])
        for form, accn, filed, period in zip(forms, accessions, filing_dates, report_dates):
            if form not in QUARTERLY_FORMS or not period:
                continue
            try:
                filed_dt = datetime.strptime(filed, "%Y-%m-%d")
            except ValueError:
                continue
            if filed_dt < since:
                continue
            qnum, fy_year, qid = fiscal_label(period, fiscal_year_end)
            out.append({
                "form": form,
                "accession": accn,
                "filed": filed,
                "period_end": period,
                "quarter": qid,
            })

    out.sort(key=lambda f: f["filed"], reverse=True)
    return out


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Auto-discover a ticker's past quarterly SEC filings."
    )
    parser.add_argument("ticker", help="Ticker symbol (e.g. ABNB)")
    parser.add_argument("--years", type=int, default=3,
                        help="Number of past years to scan (default: 3)")
    parser.add_argument("--since", metavar="YYYY-MM-DD",
                        help="Explicit start date (overrides --years)")
    parser.add_argument("--no-download", action="store_true",
                        help="Only write SOURCES.yml without downloading reports")
    args = parser.parse_args()
    setup_logging()

    ticker = args.ticker.upper()
    if args.since:
        try:
            since = datetime.strptime(args.since, "%Y-%m-%d")
        except ValueError:
            parser.error(f"invalid --since date: {args.since!r} (expected YYYY-MM-DD)")
    else:
        since = datetime.now() - relativedelta(years=args.years)
    do_download = not args.no_download

    print(f"\n{'='*60}\nDiscovering {ticker} filings since {since:%Y-%m-%d}\n{'='*60}")

    (REPO_ROOT / ticker).mkdir(exist_ok=True)
    sources = load_sources(ticker)

    cik = get_or_resolve_cik(ticker, sources)
    if not cik:
        sys.exit(f"Could not resolve CIK for {ticker}")

    filings = enumerate_filings(cik, since)
    if not filings:
        sys.exit("No quarterly filings found in window.")

    print(f"\n  Found {len(filings)} filing(s):")
    for f in filings:
        print(f"    {f['filed']}  {f['form']:5s}  {f['quarter']:12s}  period {f['period_end']}")

    # Merge into SOURCES.yml (don't clobber existing hand-entered keys).
    for f in filings:
        date = f["filed"]
        old = sources.get(date, {})
        accn_nodash = f["accession"].replace("-", "")
        sources[date] = {
            "quarter": old.get("quarter") or f["quarter"],
            "period_end": old.get("period_end") or f["period_end"],
            "report": old.get("report") or f"{EDGAR_ARCHIVE}/{int(cik)}/{accn_nodash}/",
            **{k: v for k, v in old.items() if k not in ("quarter", "period_end", "report")},
        }
    save_sources(ticker, sources)
    print(f"\n  Wrote {ticker}/SOURCES.yml")

    if not do_download:
        print("  --no-download: skipping report downloads.")
        return

    ok = 0
    for f in filings:
        date, quarter = f["filed"], sources[f["filed"]]["quarter"]
        report_path = REPO_ROOT / ticker / "quarters" / f"{date}_{quarter}-report.md"
        if report_path.exists():
            print(f"\n  {report_path.name} already exists — skipping.")
            ok += 1
            continue
        accn_nodash = f["accession"].replace("-", "")
        url = f"{EDGAR_ARCHIVE}/{int(cik)}/{accn_nodash}/"
        ok += download(ticker, date, quarter, report_path, "report", explicit_url=url)

    print(f"\nDone: {ok}/{len(filings)} report(s) available.")


if __name__ == "__main__":
    main()
