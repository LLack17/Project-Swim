# Project Swim — Monthly Report, November 2026

*Paper (simulated) portfolio, IBKR account DUT162870. Not real money. Report date: 2026-12-01. Period: 2026-11-12 (day 0, launch close) to 2026-11-30 (month-end close). First, partial month: 12 trading days.*

## 1. Summary

The portfolio fell 0.62% in its first 12 trading days while the 55/45 benchmark fell 0.99%, so it finished 0.37 points ahead. Treasuries (IEF, +1.6%) cushioned a weak stock market (VTI -3.1%), and our five stocks together lost less than VTI. No trades after launch day; Copart's first purchase waited for its checkpoint, which Copart's report date moved from Nov 19 to Dec 1.

## 2. Performance

| | Month (since inception) |
|---|---|
| **Portfolio** (after costs) | **-0.62%** |
| 55% VTI / 45% IEF benchmark | -0.99% |
| **Difference** | **+0.37 pt** |
| US CPI + 4% (second benchmark, tracked not targeted) | pending: the 4% part is +0.20% for 18 days; the CPI part needs November CPI (published mid-December) |
| Worst fall from peak (limit: -29.0%) | -3.09% (day-0 close to Nov 20); benchmark -4.09% |

**How the numbers are made:**
- Portfolio value at month-end: $989,936.63 = positions at official 4pm closes ($987,547.16) + cash and accruals ($2,389.47, from IBKR net liquidation $994,103.47 minus the $987,342 positions it showed, minus the excluded $4,372). Day-0 value $996,128.
- IBKR's own screen after the close gave $989,731 (-0.64%) because it marked some holdings at after-hours prices (for example MA 661.00 vs the 663.77 close). This report uses official closes, as the day-0 record did.
- Benchmark: 55% VTI / 45% IEF from the day-0 closes (VTI 372.62, IEF 90.21) to the Nov 30 closes (361.08, 91.63). No VTI or IEF dividend went ex in the period (IEF's last one was Nov 2), so price return = total return this month.
- Worst fall: daily portfolio values from the official closes (cash and accruals spread evenly across the month).
- Commissions of launch day ($52.35) are inside the day-0 value. Fills and commissions are real IBKR paper figures.

## 3. Holdings at month-end

| Holding | Sleeve | Shares | Close | Value | Weight | Target now | Return since day 0 | Contribution (pt) |
|---|---|---|---|---|---|---|---|---|
| IEF | Treasuries | 4,713 | 91.63 | $431,852 | 43.62% | 42.75% | +1.57% | +0.67 |
| KMLM | Managed futures | 1,703 | 29.12 | $49,591 | 5.01% | 5.00% | -2.22% | -0.11 |
| GNTX | Quality | 2,074 | 19.59 | $40,630 | 4.10% | 4.03% (half) | +1.14% | +0.05 |
| EOG | Quality | 260 | 151.52 | $39,395 | 3.98% | 4.03% (half) | -2.63% | -0.11 |
| ITW | Quality | 138 | 284.95 | $39,323 | 3.97% | 4.03% (half) | -0.63% | -0.02 |
| INGR | Quality | 432 | 88.92 | $38,413 | 3.88% | 4.03% (half) | -4.10% | -0.16 |
| MA | Long-term growth | 45 | 663.77 | $29,870 | 3.02% | 3.00% (half) | +1.71% | +0.05 |
| CPRT | Long-term growth | 0 | | | 0.00% | 0% (waits for checkpoint) | | |
| Dip slot (EHC/CL) | Quality | 0 | | | 0.00% | 0% (empty) | | |
| VTI | Unbought stock money | 882 | 361.08 | $318,473 | 32.17% | rest of 52.25% | -3.10% | -1.02 |
| Cash and accruals | | | | $2,389 | 0.24% | | | +0.04 |
| **Total** | | | | **$989,937** | **100%** | | | **-0.62** |

Contribution = day-0 weight x return since day 0.

**Biggest helper and biggest drag:** IEF (+0.67 pt): Treasuries rose as stocks fell, the hedge working as designed in a low-inflation selloff. / VTI (-1.02 pt): about a third of the portfolio sat in the broad market while stocks are bought in stages, so the market's -3.1% was the main drag.

## 4. Trades this month and why

| Date | Side | Ticker | Shares | Price | Reason (rule) |
|---|---|---|---|---|---|
| 2026-11-12 | BUY | IEF | 4,713 | 90.81 | launch (IPS 4; decision 2026-11-11) |
| 2026-11-12 | BUY | KMLM | 1,703 | 29.38 | launch |
| 2026-11-12 | BUY | EOG | 260 | 154.75 | launch, first half |
| 2026-11-12 | BUY | ITW | 138 | 291.97 | launch, first half |
| 2026-11-12 | BUY | GNTX | 2,074 | 19.50 | launch, first half |
| 2026-11-12 | BUY | MA | 45 | 663.45 | launch, first half |
| 2026-11-12 | BUY | VTI | 882 | 373.00 | launch, holds unbought stock money |
| 2026-11-12 | BUY | INGR | 432 | 93.134 | launch, first half |

Commissions this month: $52.35 (all launch day). Order sheet: `docs/launch/order_sheet_2026-11-12.md` (committed before the first trade). All fills within 0.52% of plan. No trades between day 0 and month-end.

## 5. Staged buys and watch prices

| Holding | Bought so far | Next step | Condition | Price at month-end |
|---|---|---|---|---|
| GNTX | half | second half | at or below $19.50, or 2027-05-12 deadline | $19.59 (waits) |
| EOG | half | second half | at or below $154.75, or deadline | $151.52 (bought Dec 1) |
| ITW | half | second half | at or below $291.97, or deadline | $284.95 (bought Dec 1) |
| INGR | half | second half | Feb 2027 guidance: 2027 adj. EPS $10+ | $88.92 (waits for Feb) |
| MA | half | second half | at or below $660, or deadline | $663.77 (waits) |
| CPRT | none | first half | checkpoint (Dec 1); then at or below $32.50, or deadline | Checkpoint passed Dec 1; first half Dec 2 |
| Dip slot | empty | buy | EHC at or below ~$120, CL at or below $87 | EHC / CL: neither (about 11% above each line on Dec 1) |

## 6. Thesis check (one line each)

Each line is the biggest risk named in the pitch and the checkpoint that would mean the thesis has broken. A failed checkpoint means sell or re-underwrite (IPS); price moves alone do not.

| Holding | News or results this month | Thesis intact? | Biggest risk from the pitch / what breaks the thesis |
|---|---|---|---|
| GNTX | none logged | yes | **Margin erosion continues** (operating margin 30% in 2016, 19% in 2025). Breaks if gross margin is below 32% for two quarters, or the 2027 revenue guide (late Jan) drops below $2.75B. |
| EOG | none logged | yes | **Oil falls fast** (WTI in the $60s cuts EPS about 35%), but that risk is taken on purpose. The thesis breaks on discipline or fit: 2027 capex jumps well above $6.5B (Feb plan), cash returned below 70% of free cash flow, net debt above 1x EBITDA, or EOG's correlation with IEF turns clearly positive. |
| ITW | none logged | yes | **Growth relapse** back to 1-2% (2023-25 ran flat to 2%). Breaks if organic growth is below 2% for two straight quarters, or the Feb 2027 guide drops 4%+ organic growth. |
| INGR | none logged; fell 4.1%, the weakest holding | yes | 2027 adjusted EPS guidance below $10 in February (also decides its second half). |
| MA | none logged | yes | Credit Card Competition Act moving toward law. |
| CPRT | report date moved to Dec 1 (result goes in the December report) | not yet owned | Fewer insured crashes as cars get safer: US insurance units excluding the lost customer shrinking again. |

## 7. IPS compliance

| Rule | Limit | Month-end | OK? |
|---|---|---|---|
| Largest stock | <= 12% | 4.10% (GNTX) | yes |
| Largest sector | <= 20% | about 4% (each stock in its own sector) | yes |
| Stocks per sector | <= 2 | 1 | yes |
| Stocks + VTI | 52.25% +/- 1 pt | 51.12% | **flag**: 1.1 pt under, from stocks falling and bonds rising. The band is applied per holding (no single holding 1 pt off), so no trade; the Dec 1 sheet noted the same. Watch: if this keeps happening, the IPS should say whether the band also applies to the stock total. |
| Treasuries / managed futures | 42.75% / 5% +/- 1 pt | 43.62% / 5.01% | yes |
| Leverage, shorting, options | none (options: insurance only, <= $5,000/yr) | none | yes |
| Worst fall from peak | no deeper than -29% | -3.09% | yes |
| Every trade logged with a reason | trade_log.csv | 8 of 8 | yes |
| Dividends to cash, no automatic reinvestment | IPS | checked 2026-11-30 (Receive Cash) | yes |

## 8. What I learned / what I'd do differently

Three weeks in, the main lesson is what to pay attention to. For long-term investing, the price on the day I buy and the small moves after it matter much less than I expected. What matters is value: is my thesis holding, are the risks I named staying inside their limits, and is the business's value growing over time? Price comes last, and only compared with that value. That is why I have not finished buying Gentex and Mastercard and the dip slot is still empty: each has a buy price set in advance from its value, and the market has not reached it. It is also why I waited a day on Copart for the one number its thesis depends on, instead of buying because the stock fell 7.5%.

## 9. Next month

- **Dec 2:** Copart first half (3%), funded from VTI; Copart-only run (decision 2026-12-01).
- **Early December:** first dividends (IEF monthly; VTI quarterly) arrive as cash; log them in `income_log.csv` for the January sweep.
- **Mid-December:** November CPI, to fill the CPI + 4% line.
- **2027-01-04 (first trading day):** monthly rebalance. GNTX and MA second halves if at or below their lines; dip slot check.
- **Open decisions:** EHC's dip price (finish the 2027 EPS / multiple check before EHC nears $120); when each quarterly thesis review happens (proposed: within 2 weeks of each holding's earnings). First review round February 2027 (MA reports Jan 28, INGR guidance in February).
