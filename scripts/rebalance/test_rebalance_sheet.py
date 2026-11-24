# Tests for the monthly rebalance sheet. Run from the repo root: python scripts/rebalance/test_rebalance_sheet.py
import datetime as dt
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rebalance_sheet as rb  # noqa: E402

LAUNCH_LOG = """date,time_et,account,ticker,action,shares,order_type,limit_price,fill_price,commission,amount,planned_price,price_vs_plan_pct,reason,ips_rule,notes
2026-11-12,09:43,DUT162870,IEF,BUY,4713,LMT,90.98,90.81,23.58,428011.11,90.71,0.11,launch,x,
2026-11-12,09:45,DUT162870,KMLM,BUY,1703,LMT,29.64,29.38,8.52,50042.66,29.35,0.10,launch,x,
2026-11-12,09:47,DUT162870,EOG,BUY,260,LMT,155.19,154.75,1.30,40236.30,154.42,0.21,launch,x,
2026-11-12,09:48,DUT162870,ITW,BUY,138,LMT,292.09,291.97,1.00,40292.86,290.64,0.46,launch,x,
2026-11-12,09:48,DUT162870,GNTX,BUY,2074,LMT,19.50,19.50,10.38,40453.38,19.40,0.52,launch,x,
2026-11-12,09:50,DUT162870,MA,BUY,45,LMT,665.25,663.45,1.00,29856.25,661.95,0.23,launch,x,
2026-11-12,09:53,DUT162870,VTI,BUY,882,LMT,374.82,373.00,4.41,328990.41,372.96,0.01,launch (holding for unbought stock money),x,
2026-11-12,10:20,DUT162870,INGR,BUY,432,LMT,93.45,93.134,2.16,40236.05,92.99,0.15,launch,x,
"""
PRICES = dict(IEF=90.41, KMLM=29.54, GNTX=18.79, EOG=154.91, ITW=281.67, INGR=91.11, MA=645.73, CPRT=30.86,
              EHC=140.0, CL=95.0, VTI=360.19)


def run(date, prices=None, extra_log="", argv=()):
    with tempfile.TemporaryDirectory() as d:
        log = os.path.join(d, "trade_log.csv")
        with open(log, "w") as f:
            f.write(LAUNCH_LOG + extra_log)
        args = rb.parse_args(["--date", date, "--trade-log", log, "--income-log", os.path.join(d, "none.csv"),
                              *argv])
        shares, stages, cash, _, exited = rb.read_book(log, args.income_log)
        return rb.build(dt.date.fromisoformat(date), prices or PRICES, shares, stages, cash, args, exited)


def orders(res):
    return {(r["side"], r["ticker"]) for r in res["rows"]}


def all_pass(res):
    return all(c[3] == "PASS" for c in res["checks"])


def test_book_cash_matches_log():
    with tempfile.TemporaryDirectory() as d:
        log = os.path.join(d, "t.csv")
        open(log, "w").write(LAUNCH_LOG)
        shares, stages, cash, _, _ = rb.read_book(log, None)
    assert round(cash, 2) == 1880.98, cash          # $1,000,000 - $998,119.02 (fills + $52.35 commissions)
    assert shares["VTI"] == 882 and stages["GNTX"] == {"first": ["2026-11-12"]}


def test_dec1_buys_second_halves_under_their_lines_only():
    res = run("2026-12-01")
    o = orders(res)
    assert {("BUY", "GNTX"), ("BUY", "ITW"), ("BUY", "MA"), ("SELL", "VTI")} == o, o
    assert ("BUY", "EOG") not in o and ("BUY", "INGR") not in o and ("BUY", "CPRT") not in o
    assert all_pass(res) and res["cash_after"] >= 0


def test_copart_needs_its_flag_and_never_buys_both_halves_at_once():
    res = run("2026-12-01", argv=["--copart-pass"])
    cprt = [r for r in res["rows"] if r["ticker"] == "CPRT"][0]
    assert abs(cprt["usd"] / res["value_now"] - 0.03) < 0.001          # half of 6%, even though price < $32.50
    # a later run on the same day after the first half is logged must not add the second half
    log = "2026-12-01,10:00,DUT162870,CPRT,BUY,955,LMT,31.01,30.86,1.00,29472.30,30.86,0,first half,x,\n"
    res2 = run("2026-12-01", extra_log=log, argv=["--copart-pass"])
    assert ("BUY", "CPRT") not in orders(res2)
    res3 = run("2027-01-04", extra_log=log)                             # next month, under its line: second half
    assert ("BUY", "CPRT") in orders(res3)


def test_deadline_buys_eog_but_not_ingredion():
    res = run("2027-05-12", prices={**PRICES, "EOG": 170.0})
    o = orders(res)
    assert ("BUY", "EOG") in o and ("BUY", "INGR") not in o
    assert all_pass(res)


def test_hold_blocks_buys():
    res = run("2026-12-01", argv=["--hold", "GNTX"])
    assert ("BUY", "GNTX") not in orders(res)


def test_band_sells_overweight_bonds():
    res = run("2026-12-01", prices={**PRICES, "IEF": 97.0})            # IEF about 45.5% of the portfolio
    assert ("SELL", "IEF") in orders(res)
    assert abs(res["w_after"]["IEF"] - 0.4275) < 0.001 and all_pass(res)


def test_dip_slot_single_and_double_hit():
    res = run("2026-12-01", prices={**PRICES, "EHC": 118.0})
    assert ("BUY", "EHC") in orders(res) and all_pass(res)
    ehc = [r for r in res["rows"] if r["ticker"] == "EHC"][0]
    assert abs(ehc["usd"] / res["value_now"] - 0.0805) < 0.001          # full 8.05% at once (2026-11-23)


def test_both_dip_names_hit_buys_the_deeper_discount():
    # EHC 1.7% below 120, CL 4.6% below 87: CL takes the slot (decision 2026-11-23)
    res = run("2026-12-01", prices={**PRICES, "EHC": 118.0, "CL": 83.0})
    o = orders(res)
    assert ("BUY", "CL") in o and ("BUY", "EHC") not in o and all_pass(res)
    # reversed: EHC 10% below, CL 1.1% below
    res2 = run("2026-12-01", prices={**PRICES, "EHC": 108.0, "CL": 86.0})
    assert ("BUY", "EHC") in orders(res2) and ("BUY", "CL") not in orders(res2)
    # exact tie (both 5% below): first listed, EHC
    res3 = run("2026-12-01", prices={**PRICES, "EHC": 114.0, "CL": 82.65})
    assert ("BUY", "EHC") in orders(res3) and ("BUY", "CL") not in orders(res3)


def row(date, t, act, n, px, reason):
    amt = n * px + 1.0 if act.upper() == "BUY" else n * px - 1.0
    return f"{date},10:00,DUT162870,{t},{act},{n},LMT,{px},{px},1.00,{amt:.2f},{px},0,{reason},x,\n"


# --- regression tests for the independent audit's findings (2026-11-19) ---

def test_reason_case_and_multi_day_fills():
    log = row("2026-12-01", "GNTX", "BUY", 2135, 18.79, "Second half")           # capital S still counts
    res = run("2027-01-04", prices={**PRICES, "GNTX": 21.0}, extra_log=log)
    assert not any(r["ticker"] == "GNTX" for r in res["rows"])                  # not sold back to half
    log2 = (row("2026-12-01", "CPRT", "BUY", 500, 30.86, "first half")
            + row("2026-12-02", "CPRT", "BUY", 455, 30.90, "first half"))        # first half over two days
    res2 = run("2027-01-04", prices={**PRICES, "CPRT": 36.0}, extra_log=log2)
    assert res2["stage_plan"]["CPRT"][:2] == (0.5, 0.5) and ("BUY", "CPRT") not in orders(res2)


def test_unknown_reason_or_action_stops():
    for bad in (row("2026-12-01", "EHC", "BUY", 600, 118, "dip-slot buy"),
                row("2026-12-01", "IEF", "PURCHASE", 10, 90, "rebalance")):
        try:
            run("2027-01-04", extra_log=bad)
        except SystemExit:
            continue
        raise AssertionError("bad log row was accepted")
    res = run("2026-12-01", extra_log=row("2026-11-20", "IEF", "Buy", 100, 90.40, "rebalance"))
    assert round(res["cash"], 2) == round(1880.98 - 9041.0, 2)                  # 'Buy' is a buy, not a sell


def test_hold_blocks_band_buys_too():
    res = run("2026-12-01", prices={**PRICES, "INGR": 60.0}, argv=["--hold", "INGR"])
    assert ("BUY", "INGR") not in orders(res)


def test_exited_stock_is_not_bought_back():
    log = row("2026-12-01", "EOG", "SELL", 260, 150.0, "thesis broken")
    res = run("2027-01-04", extra_log=log)
    assert ("BUY", "EOG") not in orders(res) and "exited" in res["stage_plan"]["EOG"][2]


def test_buy_limit_never_above_buy_line():
    res = run("2026-12-01", prices={**PRICES, "GNTX": 19.50, "ITW": 291.0})
    lim = {r["ticker"]: r["limit"] for r in res["rows"]}
    assert lim["GNTX"] <= 19.50 and lim["ITW"] <= 291.97


def test_cash_safe_even_if_every_order_fills_at_its_limit():
    for argv in ([], ["--copart-pass"]):
        res = run("2026-12-01", argv=argv)
        worst = res["cash"] + sum((1 if r["side"] == "SELL" else -1) * r["shares"] * r["limit"] for r in res["rows"])
        assert worst >= 0, worst


def test_negative_cash_always_sells_vti_even_if_small():
    res = run("2026-12-01", prices={**PRICES, "GNTX": 19.6, "ITW": 295, "MA": 665},
              extra_log=row("2026-11-20", "IEF", "BUY", 22, 90.40, "rebalance"))  # cash about -$110
    assert ("SELL", "VTI") in orders(res) and all_pass(res)


def test_two_dip_names_held_fails():
    log = (row("2026-12-01", "EHC", "BUY", 650, 118, "dip slot") + row("2027-01-04", "CL", "BUY", 900, 86, "dip slot"))
    res = run("2027-02-01", extra_log=log)
    assert not all_pass(res)


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"All {len(tests)} tests passed.")
