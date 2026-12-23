from unittest.mock import patch

import pytest

from investing import check_valuation as cv


def _sample_quarters(prefix: str = ""):
    def qid(n: int, y: int) -> str:
        return f"q{n}-{prefix}{y}"

    return [
        {
            "id": qid(1, 2025),
            "end_date": "2024-06-30",
            "report_date": "2024-08-01",
            "revenue": 100,
            "shares_outstanding": 10,
            "ytd_operating_cf": 30,
            "ytd_capex_ppe": 5,
            "ytd_capex_software": 3,
            "ytd_sbc": 4,
            "guidance_nq_revenue_low": 110,
            "guidance_nq_revenue_high": 130,
            "guidance_fy_revenue_low": 480,
            "guidance_fy_revenue_high": 520,
        },
        {
            "id": qid(2, 2025),
            "end_date": "2024-09-30",
            "report_date": "2024-11-01",
            "revenue": 120,
            "shares_outstanding": 10,
            "ytd_operating_cf": 70,
            "ytd_capex_ppe": 12,
            "ytd_capex_software": 7,
            "ytd_sbc": 9,
            "guidance_nq_revenue_low": 0,
            "guidance_nq_revenue_high": 0,
            "guidance_fy_revenue_low": 0,
            "guidance_fy_revenue_high": 0,
        },
        {
            "id": qid(3, 2025),
            "end_date": "2024-12-31",
            "report_date": "2025-02-01",
            "revenue": 130,
            "shares_outstanding": 10,
            "ytd_operating_cf": 115,
            "ytd_capex_ppe": 20,
            "ytd_capex_software": 12,
            "ytd_sbc": 15,
        },
        {
            "id": qid(4, 2025),
            "end_date": "2025-03-31",
            "report_date": "2025-05-01",
            "revenue": 150,
            "shares_outstanding": 10,
            "ytd_operating_cf": 160,
            "ytd_capex_ppe": 30,
            "ytd_capex_software": 18,
            "ytd_sbc": 22,
            "guidance_nq_revenue_low": 100,
            "guidance_nq_revenue_high": 100,
        },
    ]


def test_fx_conversion_applied_to_ttm_and_fwd_ps_nq():
    data = {"unit": "millions", "currency": "CNY", "quarters": _sample_quarters()}
    with patch.object(cv, "fetch_fx_rate", return_value=7.0), patch.object(cv, "load_closes", return_value=None):
        res = cv.compute_official("JD", data, price=10.0)

    # mktcap = $10 * 10M shares = $100M USD
    assert res["mktcap"] == pytest.approx(100e6)
    # TTM rev = 500M CNY / 7 = 71.42857M USD
    assert res["rev_ttm"] == pytest.approx(500e6 / 7.0)
    # Last 3 actual quarters (120 + 130 + 150 = 400M CNY) + NQ guide (100M CNY) = 500M CNY
    expected_fwd_ps_nq = 100.0 / (500.0 / 7.0)
    assert res["fwd_ps_nq"][0] == pytest.approx(expected_fwd_ps_nq)
    assert res["fwd_ps_nq"][1] == pytest.approx(expected_fwd_ps_nq)


def test_ytd_differencing_and_fcf_flavours():
    data = {"unit": "millions", "currency": "USD", "quarters": _sample_quarters()}
    with patch.object(cv, "fetch_fx_rate", return_value=1.0), patch.object(cv, "load_closes", return_value=None):
        res = cv.compute_official("TEST", data, price=10.0)

    by_id = {c["id"]: c for c in res["cols"]}
    # Q2 standalone: OCF = 70 - 30 = 40; PPE = 12 - 5 = 7; SW = 7 - 3 = 4; SBC = 9 - 4 = 5
    q2 = by_id["q2-2025"]
    assert q2["ocf"] == 40
    assert q2["fcf_co"] == 33           # 40 - 7
    assert q2["fcf_strict"] == 29       # 40 - (7 + 4)
    assert q2["fcf_co_sbc"] == 28       # 33 - 5
    assert q2["fcf_strict_sbc"] == 24   # 29 - 5

    # FY-2025 aggregate: OCF = 160, PPE = 30, SW = 18, SBC = 22
    fy = by_id["FY-2025"]
    assert fy["fcf_co"] == 130
    assert fy["fcf_strict"] == 112
    assert fy["fcf_strict_sbc"] == 90


@pytest.mark.parametrize("prefix", ["", "fy"])
def test_vs_nq_guid_lookup_and_zero_division_guards(prefix):
    data = {"unit": "millions", "currency": "USD", "quarters": _sample_quarters(prefix=prefix)}
    with patch.object(cv, "fetch_fx_rate", return_value=1.0), patch.object(cv, "load_closes", return_value=None):
        res = cv.compute_official("TEST", data, price=10.0)

    by_id = {c["id"]: c for c in res["cols"]}
    q1 = by_id[f"q1-{prefix}2025"]
    q2 = by_id[f"q2-{prefix}2025"]

    # Q1 guided [110, 130] (mid 120), Q2 actual was 120 -> 0.0% surprise
    assert q1["vs_nq_guid"] == pytest.approx(0.0)
    # Q1 guided FY [480, 520] (mid 500), FY actual was 500 -> 0.0% surprise
    assert q1["vs_fy_guid"] == pytest.approx(0.0)
    # Q2 has zero guidance -> safely yields None instead of ZeroDivisionError
    assert q2["vs_nq_guid"] is None
    assert q2["vs_fy_guid"] is None
    assert q2["guid_ps"] is None
