from datetime import date, datetime

import numpy as np
import pandas as pd

from investing import check_price, discover_filings, fetch_short_interest, fetch_sources, volume_profile
from investing.lib import as_date, escape_markdown, fmt_px, fmt_rel, fmt_vol, shade_vol


def test_fiscal_label_calendar_and_off_calendar():
    assert discover_filings.fiscal_label("2025-09-30", "1231") == (3, "2025", "q3-2025")
    assert discover_filings.fiscal_label("2025-12-31", "1231") == (4, "2025", "q4-2025")
    # Fiscal year ending June 30: Sep 30 is Q1 of next FY
    assert discover_filings.fiscal_label("2025-09-30", "0630") == (1, "2026", "q1-fy2026")
    assert discover_filings.fiscal_label("2026-06-30", "0630") == (4, "2026", "q4-fy2026")


def test_insert_fields_preserves_comments_and_anchors():
    lines = [
        "# header comment",
        "unit: thousands",
        "quarters:",
        "  - id: q1-2025",
        "    end_date: 2025-03-31",
        "    shares_outstanding: 50000",
        "  - id: q2-2025",
        "    end_date: 2025-06-30",
    ]
    updates = {
        "q1-2025": (1234.5, date(2025, 3, 31)),
        "q2-2025": (987, date(2025, 6, 30)),
    }
    out = "\n".join(fetch_short_interest.insert_fields(lines, updates))
    assert "# header comment\n" in out
    assert "    shares_outstanding: 50000\n    shares_short: 1234.5\n    short_settlement_date: 2025-03-31\n" in out
    assert "    end_date: 2025-06-30\n    shares_short: 987\n    short_settlement_date: 2025-06-30" in out


def test_as_date_handles_datetime_date_and_strings():
    dt = datetime(2026, 3, 15, 16, 5)
    d = as_date(dt)
    assert type(d) is date and d == date(2026, 3, 15)
    assert as_date(date(2026, 1, 2)) == date(2026, 1, 2)
    assert as_date("2026-04-01T00:00:00Z") == date(2026, 4, 1)
    assert as_date("invalid") is None
    assert as_date(None) is None


def test_escape_markdown_and_formatters():
    assert escape_markdown("~$100M and \\$50M and \\~5%") == r"\~\$100M and \$50M and \~5%"
    assert fmt_px(float("nan")) == "[dim]·[/]"
    assert fmt_px(12.345) == "12.35"
    assert fmt_vol(2_500_000) == "2.5M"
    assert fmt_vol(12_400) == "12K"
    assert fmt_rel(0.052) == "[green]+5.2%[/]"
    assert fmt_rel(-0.031) == "[red]-3.1%[/]"
    assert shade_vol("2.5M") == "[dim]2.5M[/]"
    assert shade_vol("[dim]·[/]") == "[dim]·[/]"


def test_check_price_zero_division_guards():
    assert check_price.pair_arrows(0.0, 0.0, 0.0) == ("→→", "yellow")
    idx = pd.date_range("2025-01-01", periods=25, freq="B")
    df0 = pd.DataFrame({"Close": [10.0] * 25, "Volume": [0.0] * 25}, index=idx)
    assert check_price.rvol(df0, idx[-5], idx[-1], periods=(5, 10, 20)) == "n/a"


def test_fetch_sources_html_unescape_and_nested_tables():
    assert fetch_sources._cell_text("<td>~$100 &amp; &#8364;50</td>") == r"\~\$100 & €50"
    nested = "<table><tr><td><table><tr><td>inner</td></tr></table></td></tr></table><p>mid</p><table><tr><td>b</td></tr></table>"
    spans = fetch_sources._iter_top_level_tables(nested)
    assert len(spans) == 2


def test_volume_profile_corrupt_cache_and_poc(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{corrupt")
    assert volume_profile._read_cache(p) == {}
    idx = pd.date_range("2026-01-05 15:00", periods=10, freq="B", tz="UTC")
    df = pd.DataFrame(
        {"High": np.linspace(10, 20, 10), "Low": np.linspace(9, 19, 10), "Volume": [100] * 10},
        index=idx,
    )
    poc = volume_profile._poc_midpoint(df, 5)
    assert poc is not None and 13.0 <= poc <= 20.0
