# Monthly rebalance sheet: reads the trade log, applies the IPS and decision-log rules, and prints the orders and
# pre-trade checks for this month's rebalance. It never places an order: Landon reviews the sheet, commits it, then
# trades by hand in IBKR, exactly like launch day.
#
# Usage, from the repo root, on the rebalance morning (around 9:40 ET, first trading day of the month):
#     python scripts/rebalance/rebalance_sheet.py --date 2026-12-01                    # prices from Yahoo
#     python scripts/rebalance/rebalance_sheet.py --date 2026-12-01 --copart-pass      # Copart checkpoint passed
#     python scripts/rebalance/rebalance_sheet.py --price GNTX=18.80 ...                # override any price
#     python scripts/rebalance/rebalance_sheet.py --hold EOG                            # thesis under review: no buys
# Output: docs/rebalance/rebalance_<date>.md and data/trades/planned_orders_<date>.csv
#
# Rules (nothing here is a new decision; each comes from the IPS v1 or a dated decision-log row):
#   Mix 52.25% US stocks / 42.75% IEF / 5% KMLM. Full weights: quality 8.05% (GNTX, EOG, ITW, INGR, dip slot),
#   long-term growth 6% (CPRT, MA). Money not yet in a stock sits in VTI, so stocks + VTI = 52.25%.
#   Staged buying (2026-11-18): a second half is bought at a monthly rebalance once its buy condition is met and the
#   thesis passed its last check; anything unbought is bought at the first rebalance on or after 2027-05-12.
#     Buy lines: GNTX <= 19.50, EOG <= 154.75, ITW <= 291.97, MA <= 660, CPRT <= 32.50.
#     INGR: only on --ingr-guidance-pass (Feb 2027: 2027 adjusted EPS guided at $10+); no deadline buy.
#     CPRT first half: only on --copart-pass (fiscal Q1 2027 checkpoint, report on 2026-12-01).
#     A second half is never bought at the same rebalance as its first half.
#   Dip slot (2026-11-08): EHC at or below 120 or CL at or below 87; the first to get there takes the slot, bought
#   at its full 8.05% at once (2026-11-23). If both are at or below their prices at the same rebalance, the one
#   furthest below its price (largest % discount) takes it; an exact tie goes to the first listed, EHC (2026-11-23).
#   Rebalance (IPS): trade a holding back to its target only if it is 1+ point off. Staged buys go to their new
#   target regardless. VTI takes the remainder (it funds the buys and absorbs dividends), planned as if every order
#   fills at its limit so cash cannot go below zero; VTI buys under $1,000
#   are skipped (cash waits), VTI sells never are. Exited stocks are not re-bought without a new decision.
#   Limits: <= 12% per stock, <= 20% per sector, <= 2 stocks per sector, approved names only, cash never below zero.
import argparse
import csv
import datetime as dt
import math
import os
import sys

BASE_CAPITAL = 1_000_000
STOCK_TARGET = 0.5225
BOND_TARGET, MF_TARGET = 0.4275, 0.05
CAP_STOCK, CAP_SECTOR, MAX_PER_SECTOR = 0.12, 0.20, 2
REBAL_BAND = 0.01                     # 1 point
MIN_VTI_TRADE = 1_000                 # VTI sweeps below this wait as cash; VTI sales are never skipped (2026-11-23)
CASH_BUFFER = 300                     # kept in portfolio cash for commissions (decision 2026-11-23)
DEADLINE = dt.date(2027, 5, 12)
STAGED_REASONS = ("launch", "first half", "second half", "dip slot", "deadline")

# ticker: (name, sleeve, sector, full weight, buy line for the next stage or None, limit buffer)
STOCKS = {
    "GNTX": ("Gentex", "Quality", "Consumer cyclical", 0.0805, 19.50, 0.005),
    "EOG":  ("EOG Resources", "Quality", "Energy", 0.0805, 154.75, 0.005),
    "ITW":  ("Illinois Tool Works", "Quality", "Industrials", 0.0805, 291.97, 0.005),
    "INGR": ("Ingredion", "Quality", "Consumer defensive", 0.0805, None, 0.005),
    "MA":   ("Mastercard", "Long-term growth", "Financials", 0.06, 660.00, 0.005),
    "CPRT": ("Copart", "Long-term growth", "Industrials", 0.06, 32.50, 0.005),
}
DIP_SLOT = {"EHC": ("Encompass Health", "Healthcare", 120.00), "CL": ("Colgate-Palmolive", "Consumer defensive", 87.00)}
DIP_WEIGHT = 0.0805
FUNDS = {
    "IEF":  ("iShares 7-10 Year Treasury Bond ETF", "Bonds", BOND_TARGET, 0.003),
    "KMLM": ("KraneShares Mount Lucas Managed Futures", "Managed futures", MF_TARGET, 0.010),
}
VTI = ("VTI", "Vanguard Total Stock Market ETF", 0.005)
APPROVED = set(STOCKS) | set(DIP_SLOT) | set(FUNDS) | {"VTI"}
PRICED = list(FUNDS) + list(STOCKS) + list(DIP_SLOT) + ["VTI"]


def parse_args(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--date", default=dt.date.today().isoformat())
    p.add_argument("--price", action="append", default=[], help="TICKER=PRICE override (repeatable)")
    p.add_argument("--no-fetch", action="store_true")
    p.add_argument("--copart-pass", action="store_true", help="Copart's checkpoint passed: buy its first half")
    p.add_argument("--ingr-guidance-pass", action="store_true", help="Ingredion guided 2027 adj. EPS >= $10")
    p.add_argument("--hold", action="append", default=[], help="TICKER whose thesis is under review: no buys")
    p.add_argument("--trade-log", default="data/trades/trade_log.csv")
    p.add_argument("--income-log", default="data/trades/income_log.csv")
    p.add_argument("--out-md", default=None)
    p.add_argument("--out-csv", default=None)
    return p.parse_args(argv)


def fetch_prices(tickers):
    import yfinance as yf
    out = {}
    for t in tickers:
        fi = yf.Ticker(t).fast_info
        try:
            px = fi.last_price
        except Exception:
            px = fi["lastPrice"]
        if not px or px <= 0:
            raise ValueError(f"{t}: no price from Yahoo; pass --price {t}=...")
        out[t] = float(px)
    return out


FIRST_REASONS = ("launch", "first half")
SECOND_REASONS = ("second half", "deadline")
DIP_REASONS = ("dip slot",)
OTHER_BUY_REASONS = ("rebalance",)


def read_book(trade_log, income_log):
    """Shares held, book cash and staged-buy history from the logs. Book cash = $1,000,000 - buys + sells + income.

    stages[t] = {"first": [dates], "second": [dates], "dip": [dates]} from BUY reasons (case-insensitive). A stage
    counts once however many rows or days its fills take. When sells take a holding to zero shares, its stages reset
    (an exited stock is not re-bought without a new decision). Unknown actions or reasons stop the script."""
    shares, stages, exited, cash = {}, {}, set(), float(BASE_CAPITAL)
    with open(trade_log) as f:
        for i, r in enumerate(csv.DictReader(f), 2):
            t, n, amt = r["ticker"].strip().upper(), int(r["shares"]), float(r["amount"])
            action = r["action"].strip().upper()
            reason = r["reason"].strip().lower()
            if action == "BUY":
                shares[t] = shares.get(t, 0) + n
                cash -= amt
                exited.discard(t)
                if t in STOCKS or t in DIP_SLOT:
                    kind = ("first" if reason.startswith(FIRST_REASONS) else
                            "second" if reason.startswith(SECOND_REASONS) else
                            "dip" if reason.startswith(DIP_REASONS) else
                            None if reason.startswith(OTHER_BUY_REASONS) else "bad")
                    if kind == "bad":
                        raise SystemExit(f"trade_log.csv line {i}: BUY {t} has reason '{r['reason']}'. Stock buys "
                                         "must start with: launch, first half, second half, deadline, dip slot or "
                                         "rebalance. Fix the log and re-run.")
                    if kind:
                        stages.setdefault(t, {}).setdefault(kind, set()).add(r["date"])
            elif action == "SELL":
                shares[t] = shares.get(t, 0) - n
                cash += amt
                if shares[t] == 0 and (t in STOCKS or t in DIP_SLOT):
                    stages.pop(t, None)
                    exited.add(t)
            else:
                raise SystemExit(f"trade_log.csv line {i}: action '{r['action']}' is not BUY or SELL.")
    income = 0.0
    if income_log and os.path.exists(income_log):
        with open(income_log) as f:
            for r in csv.DictReader(f):
                income += float(r["amount"])
    cash += income
    stages = {t: {k: sorted(v) for k, v in d.items()} for t, d in stages.items()}
    held = {t: n for t, n in shares.items() if n}
    return held, stages, cash, income, exited


def plan_stages(today, prices, stages, args, shares=None, exited=()):
    """Return {ticker: (old_fraction, new_fraction, reason)} for each stock and the dip-slot decision."""
    out, notes = {}, []
    hold = {h.upper() for h in args.hold}
    past_deadline = today >= DEADLINE
    for t, (name, sleeve, _, _, line, _) in STOCKS.items():
        st = stages.get(t, {})
        old = 1.0 if st.get("second") else 0.5 if st.get("first") else 0.0
        new, why = old, "no change"
        bought_today = today.isoformat() in st.get("first", [])
        px = prices[t]
        if t in exited:
            why = "exited (sold to zero): re-entry needs a new decision"
        elif t in hold:
            why = "on hold: thesis under review (--hold), no buys"
        elif old == 0 and t == "CPRT":
            if args.copart_pass:
                new, why = 0.5, "first half: checkpoint passed (--copart-pass)"
            else:
                why = "first half waits for its checkpoint (run with --copart-pass once it passes)"
        elif old == 0.5 and bought_today:
            why = "first half bought this rebalance; second half no earlier than next month"
        elif old == 0.5 and t == "INGR":
            if args.ingr_guidance_pass:
                new, why = 1.0, "second half: 2027 guidance >= $10 (--ingr-guidance-pass)"
            else:
                why = "second half waits for February 2027 guidance (no deadline buy; thesis review if it fails)"
        elif old == 0.5:
            if px <= line:
                new, why = 1.0, f"second half: price ${px:,.2f} at or below buy line ${line:,.2f}"
            elif past_deadline:
                new, why = 1.0, f"second half: deadline {DEADLINE} reached (price ${px:,.2f} above line ${line:,.2f})"
            else:
                why = f"second half waits: price ${px:,.2f} above buy line ${line:,.2f} (deadline {DEADLINE})"
        elif old == 1.0:
            why = "full position"
        out[t] = (old, new, why)
    # dip slot
    shares = shares or {}
    held_dip = [t for t in DIP_SLOT if shares.get(t, 0) > 0]
    dip = None
    if len(held_dip) > 1:
        notes.append(f"More than one dip-slot name is held ({', '.join(held_dip)}): the slot holds one. "
                     "Decide which to keep before trading.")
    if held_dip:
        dip = (held_dip[0], 1.0, 1.0, "dip slot already filled")
    elif [t for t in DIP_SLOT if t in exited]:
        notes.append("The dip-slot name was sold to zero: refilling the slot needs a new decision.")
    else:
        hits = [t for t, (_, _, line) in DIP_SLOT.items() if prices[t] <= line and t not in hold]
        if len(hits) == 1:
            dip = (hits[0], 0.0, 1.0, f"dip slot: {hits[0]} at ${prices[hits[0]]:,.2f}, at or below "
                                      f"${DIP_SLOT[hits[0]][2]:,.2f}")
        elif len(hits) > 1:
            disc = {t: round(1 - prices[t] / DIP_SLOT[t][2], 6) for t in hits}        # rounded so ties are exact
            pick = max(hits, key=lambda t: disc[t])                       # max keeps the first listed on a tie
            dip = (pick, 0.0, 1.0, f"dip slot: {pick} at ${prices[pick]:,.2f}, {disc[pick]:.1%} below "
                                   f"${DIP_SLOT[pick][2]:,.2f}; deepest discount of "
                                   + ", ".join(f"{t} {disc[t]:.1%}" for t in hits) + " (decision 2026-11-23)")
    return out, dip, notes


def build(today, prices, shares, stages, cash, args, exited=()):
    missing = [t for t in shares if t not in prices]
    if missing:
        raise SystemExit(f"No price for {', '.join(missing)} (held in the trade log). Pass --price TICKER=... ; if it "
                         "is not an approved name, that is a problem to fix first.")
    hold = {h.upper() for h in args.hold}
    stage_plan, dip, notes = plan_stages(today, prices, stages, args, shares, exited)
    value_now = sum(n * prices[t] for t, n in shares.items()) + cash

    # targets in dollars
    target = {}
    for t, (old, new, _) in stage_plan.items():
        target[t] = value_now * STOCKS[t][3] * new
    if dip:
        target[dip[0]] = value_now * DIP_WEIGHT * dip[2]
    for t, (_, _, w, _) in FUNDS.items():
        target[t] = value_now * w

    rows = []

    def limit_for(t, side, cap=None):
        px = prices[t]
        buf = STOCKS[t][5] if t in STOCKS else FUNDS[t][3] if t in FUNDS else VTI[2] if t == "VTI" else 0.005
        if side == "BUY":
            lim = math.floor(px * (1 + buf) * 100 + 1e-9) / 100          # round down: never above price + buffer
            return min(lim, cap) if cap else lim                         # never above a buy line
        return math.ceil(px * (1 - buf) * 100 - 1e-9) / 100              # round up: never below price - buffer

    def add(t, name, sleeve, new_sh, reason, cap=None):
        cur = shares.get(t, 0)
        d = new_sh - cur
        if d == 0:
            return
        side = "BUY" if d > 0 else "SELL"
        if side == "BUY" and t in hold:
            notes.append(f"{t}: buy of {d} shares skipped because it is on hold (--hold).")
            return False
        rows.append(dict(ticker=t, name=name, sleeve=sleeve, side=side, shares=abs(d), ref_price=prices[t],
                         usd=abs(d) * prices[t], limit=limit_for(t, side, cap), reason=reason))
        return True

    after = dict(shares)
    # 1) staged buys: go to new target regardless of the band
    for t, (old, new, why) in stage_plan.items():
        if new > old:
            want = math.floor(target[t] / prices[t])
            line = STOCKS[t][4] if why.startswith("second half: price") else None
            add(t, STOCKS[t][0], STOCKS[t][1], want, why, cap=line)
            after[t] = want
    if dip and dip[1] == 0.0:
        t = dip[0]
        want = math.floor(target[t] / prices[t])
        add(t, DIP_SLOT[t][0], "Quality (dip slot)", want, dip[3], cap=DIP_SLOT[t][2])
        after[t] = want
    # 2) rebalance band: everything else held (except VTI) only if 1+ point off its target
    band_report = []
    for t in list(STOCKS) + list(DIP_SLOT) + list(FUNDS):
        if t not in target or (t in stage_plan and stage_plan[t][1] > stage_plan[t][0]) or \
                (dip and t == dip[0] and dip[1] == 0.0):
            continue
        cur_w = shares.get(t, 0) * prices[t] / value_now
        tgt_w = target[t] / value_now
        off = cur_w - tgt_w
        band_report.append((t, cur_w, tgt_w, off))
        if abs(off) >= REBAL_BAND - 1e-12:
            want = math.floor(target[t] / prices[t])
            name = STOCKS.get(t, FUNDS.get(t, DIP_SLOT.get(t)))[0]
            if add(t, name, "rebalance", want, f"rebalance: {cur_w:.2%} vs target {tgt_w:.2%} (1-point band)") \
                    is not False:
                after[t] = want
    # 3) VTI takes the remainder. Cash is planned at the worst case (every buy at its limit, every sell at its
    #    limit), so the account cannot go below zero whatever the fills; anything better stays as cash.
    worst_cash = cash - sum(r["shares"] * r["limit"] for r in rows if r["side"] == "BUY") \
        + sum(r["shares"] * r["limit"] for r in rows if r["side"] == "SELL")
    vti_cur = shares.get("VTI", 0)
    vti_buy_lim, vti_sell_lim = limit_for("VTI", "BUY"), limit_for("VTI", "SELL")
    if worst_cash < CASH_BUFFER:                                      # must sell VTI; never skipped
        n = math.ceil((CASH_BUFFER - worst_cash) / vti_sell_lim)
        if n > vti_cur:
            notes.append(f"VTI ({vti_cur} shares) cannot fund this month's trades (needs {n}). Do not trade: the "
                         "buys must be scaled down or funded another way, by a new decision.")
            n = vti_cur
        if n:
            add("VTI", VTI[1], "Holding (unbought stock money)", vti_cur - n,
                "remainder: sold to fund this month's buys")
            after["VTI"] = vti_cur - n
    else:
        n = math.floor((worst_cash - CASH_BUFFER) / vti_buy_lim)
        if n * prices["VTI"] >= MIN_VTI_TRADE:
            add("VTI", VTI[1], "Holding (unbought stock money)", vti_cur + n, "remainder: sweeps cash and dividends")
            after["VTI"] = vti_cur + n
        elif n:
            notes.append(f"VTI buy under ${MIN_VTI_TRADE:,} (about ${n * prices['VTI']:,.0f}): skipped; cash waits "
                         "for next month.")
    worst_cash_after = cash - sum(r["shares"] * r["limit"] for r in rows if r["side"] == "BUY") \
        + sum(r["shares"] * r["limit"] for r in rows if r["side"] == "SELL")
    rows.sort(key=lambda r: (r["side"] != "SELL", r["ticker"] == "VTI"))     # sells first, VTI buy last
    # VTI sells must come first to fund buys: put a VTI SELL at the very top
    rows.sort(key=lambda r: (not (r["ticker"] == "VTI" and r["side"] == "SELL"), r["side"] != "SELL",
                             r["ticker"] == "VTI"))

    cash_after = value_now - sum(n * prices[t] for t, n in after.items())
    w_after = {t: n * prices[t] / value_now for t, n in after.items()}
    stock_names = [t for t in after if t in STOCKS or t in DIP_SLOT]
    exposure = sum(w_after[t] for t in stock_names) + w_after.get("VTI", 0)

    checks = []

    def chk(name, limit, value, ok):
        checks.append((name, limit, value, "PASS" if ok else "FAIL"))

    # The 1-point band applies at sleeve level too: Treasuries or managed futures inside their band but overweight
    # leave stocks + VTI underweight by the same amount, which the band allows.
    if abs(exposure - STOCK_TARGET) >= REBAL_BAND:
        notes.append(f"Stocks + VTI is {exposure:.2%} after trades, 1+ point from {STOCK_TARGET:.2%}, although no "
                     "single holding is 1 point off. The IPS band is per holding, so nothing is traded for this; "
                     "flag it in the monthly report.")
    if stock_names:
        big = max(stock_names, key=lambda t: w_after[t])
        chk("Largest stock after trades", f"<= {CAP_STOCK:.0%}", f"{w_after[big]:.2%} ({big})", w_after[big] <= CAP_STOCK)
    sec, cnt = {}, {}
    for t in stock_names:
        s = STOCKS[t][2] if t in STOCKS else DIP_SLOT[t][1]
        sec[s] = sec.get(s, 0) + w_after[t]
        cnt[s] = cnt.get(s, 0) + 1
    worst_full, worst_cnt, wf_name, wc_name = 0.0, 0, "", ""
    for d, (_, d_sec, _) in DIP_SLOT.items():          # at full size, under either dip fill
        fs, fc = {}, {}
        for t, v in STOCKS.items():
            fs[v[2]] = fs.get(v[2], 0) + v[3]
            fc[v[2]] = fc.get(v[2], 0) + 1
        fs[d_sec] = fs.get(d_sec, 0) + DIP_WEIGHT
        fc[d_sec] = fc.get(d_sec, 0) + 1
        s1, s2 = max(fs, key=fs.get), max(fc, key=fc.get)
        if fs[s1] > worst_full:
            worst_full, wf_name = fs[s1], f"{s1}, if {d} fills the dip slot"
        if fc[s2] > worst_cnt:
            worst_cnt, wc_name = fc[s2], f"{s2}, if {d} fills the dip slot"
    s_now = max(sec, key=sec.get) if sec else "-"
    chk("Largest sector after trades", f"<= {CAP_SECTOR:.0%}", f"{sec.get(s_now, 0):.2%} ({s_now})",
        sec.get(s_now, 0) <= CAP_SECTOR + 1e-9)
    chk("Largest sector at full size", f"<= {CAP_SECTOR:.0%}", f"{worst_full:.2%} ({wf_name})",
        worst_full <= CAP_SECTOR + 1e-9)
    chk("Stocks per sector at full size", f"<= {MAX_PER_SECTOR}", f"{worst_cnt} ({wc_name})", worst_cnt <= MAX_PER_SECTOR)
    c_now = max(cnt, key=cnt.get) if cnt else "-"
    chk("Stocks per sector after trades", f"<= {MAX_PER_SECTOR}", f"{cnt.get(c_now, 0)} ({c_now})",
        cnt.get(c_now, 0) <= MAX_PER_SECTOR)
    dips = [t for t in after if t in DIP_SLOT and after[t] > 0]
    chk("At most one dip-slot name", "<= 1", ", ".join(dips) or "none", len(dips) <= 1)
    chk("Only approved names", "decision log", ", ".join(sorted(after)), all(t in APPROVED for t in after))
    chk("No leverage: cash after trades >= 0", ">= $0 even if every order fills at its limit",
        f"${worst_cash_after:,.2f} (at reference prices ${cash_after:,.2f})", worst_cash_after >= 0)
    chk("No blocking notes", "none", "see Notes" if any(n.startswith(("VTI (", "More than one")) for n in notes)
        else "none", not any(n.startswith(("VTI (", "More than one")) for n in notes))
    chk("No shares sold that are not owned", "none", "none" if all(n >= 0 for n in after.values()) else "SHORT",
        all(n >= 0 for n in after.values()))
    for t, w in ((t, FUNDS[t][2]) for t in FUNDS):
        chk(f"{t} within 1 pt of target after trades", f"{w:.2%} +/- 1 pt", f"{w_after.get(t, 0):.2%}",
            abs(w_after.get(t, 0) - w) < REBAL_BAND)
    return dict(rows=rows, checks=checks, notes=notes, stage_plan=stage_plan, dip=dip, band=band_report, exited=exited,
                value_now=value_now, cash=cash, cash_after=cash_after, after=after, w_after=w_after)


def to_markdown(date, res, prices, income, src):
    L = [f"# Monthly rebalance sheet — {date}", "",
         "Account: IBKR paper DUT162870. Portfolio value from the trade log at today's prices (book cash = $1,000,000 "
         "- buys + sells + dividends/interest logged); the excluded ~$4,372 is not part of it. Rules: IPS v1 and the "
         "decision log (staged buys 2026-11-18). Generated by `scripts/rebalance/rebalance_sheet.py`.", "",
         f"Prices: {src}.", "",
         f"**Portfolio value now: ${res['value_now']:,.2f}** (book cash ${res['cash']:,.2f}, of which "
         f"${income:,.2f} logged income).", "", "## Staged buys this month", "",
         "| Ticker | Held now | After | Why |", "|---|---|---|---|"]
    frac = {0.0: "none", 0.5: "half", 1.0: "full"}
    for t, (old, new, why) in res["stage_plan"].items():
        held = "exited" if t in res["exited"] else frac[old]
        L.append(f"| {t} | {held} | {held if t in res['exited'] else frac[new]} | {why} |")
    d = res["dip"]
    if d:
        dip_why = d[3]
    else:
        hits = [t for t, v in DIP_SLOT.items() if prices[t] <= v[2]]
        dip_why = (f"EHC ${prices['EHC']:,.2f} (line $120), CL ${prices['CL']:,.2f} (line $87): "
                   + ("neither at its price" if not hits else f"{' and '.join(hits)} at price; see Notes"))
    L.append(f"| Dip slot | {d[0] + ' ' + frac[d[1]] if d else 'empty'} | {d[0] + ' ' + frac[d[2]] if d else 'empty'} | "
             f"{dip_why} |")
    L += ["", "## Rebalance band (1 point)", "", "| Holding | Now | Target | Off by | Trade? |", "|---|---|---|---|---|"]
    for t, c, g, off in res["band"]:
        L.append(f"| {t} | {c:.2%} | {g:.2%} | {off * 100:+.2f} pt | {'yes' if abs(off) >= REBAL_BAND - 1e-12 else 'no'} |")
    L += ["", "## Orders (place in this order: sells first, VTI buy last)", ""]
    if res["rows"]:
        L += ["| # | Side | Ticker | Shares | Ref. price | About $ | Limit | Why |", "|---|---|---|---|---|---|---|---|"]
        for i, r in enumerate(res["rows"], 1):
            L.append(f"| {i} | **{r['side']}** | **{r['ticker']}** | {r['shares']:,} | ${r['ref_price']:,.2f} | "
                     f"${r['usd']:,.0f} | ${r['limit']:,.2f} | {r['reason']} |")
        L += ["", "Limit = reference price + buffer for buys (never pay more), - buffer for sells (never take less). "
              "Cash is planned as if every order filled at its limit, so it cannot go below zero; better fills leave extra cash, "
              "swept into VTI next month. Second-half and dip-slot buy limits never exceed the buy line.", "",
              "**Logging:** in `trade_log.csv`, give staged buys the reason `first half`, `second half` or `dip slot` "
              "(exactly; next month's sheet counts them), and everything else `rebalance`. Dividends and interest "
              "credited go in `data/trades/income_log.csv` so they are swept into VTI."]
    else:
        L.append("No trades this month.")
    if res["notes"]:
        L += ["", "## Notes", ""] + [f"- {n}" for n in res["notes"]]
    L += ["", "## Weights after trades", "", "| Holding | Weight |", "|---|---|"]
    for t in sorted(res["after"], key=lambda t: -res["w_after"][t]):
        L.append(f"| {t} | {res['w_after'][t]:.2%} |")
    L.append(f"| Cash | {res['cash_after'] / res['value_now']:.2%} (${res['cash_after']:,.2f}) |")
    L += ["", "## Pre-trade checks", "", "| Check | Limit | After trades | Result |", "|---|---|---|---|"]
    L += [f"| {a} | {b} | {c} | **{d}** |" for a, b, c, d in res["checks"]]
    ok = all(c[3] == "PASS" for c in res["checks"])
    L += ["", "**All checks pass: OK to trade.**" if ok else "**A CHECK FAILED: do not trade until it is resolved.**"]
    return "\n".join(L) + "\n", ok


def main(argv=None):
    a = parse_args(argv)
    today = dt.date.fromisoformat(a.date)
    overrides = {}
    for s in a.price:
        t, v = s.split("=")
        overrides[t.strip().upper()] = float(v)
    missing = [t for t in PRICED if t not in overrides]
    if missing and a.no_fetch:
        raise SystemExit(f"--no-fetch needs a price for: {', '.join(missing)}")
    fetched = fetch_prices(missing) if missing else {}
    prices = {**fetched, **overrides}
    src = ("Yahoo last price at run time" if fetched and not overrides else
           "manual" if not fetched else f"Yahoo, with manual overrides for {', '.join(sorted(overrides))}")
    shares, stages, cash, income, exited = read_book(a.trade_log, a.income_log)
    res = build(today, prices, shares, stages, cash, a, exited)
    md, ok = to_markdown(a.date, res, prices, income, src + f" (run {dt.datetime.now():%Y-%m-%d %H:%M})")
    out_md = a.out_md or f"docs/rebalance/rebalance_{a.date}.md"
    out_csv = a.out_csv or f"data/trades/planned_orders_{a.date}.csv"
    for p in (out_md, out_csv):
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(out_md, "w") as f:
        f.write(md)
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order", "side", "ticker", "shares", "ref_price", "usd", "limit", "reason"])
        for i, r in enumerate(res["rows"], 1):
            w.writerow([i, r["side"], r["ticker"], r["shares"], f"{r['ref_price']:.2f}", f"{r['usd']:.2f}",
                        f"{r['limit']:.2f}", r["reason"]])
    print(md)
    print(f"Saved {out_md} and {out_csv}")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
