# Project Swim — Monthly Report, <Month YYYY>

*Paper (simulated) portfolio, IBKR account DUT162870. Not real money. Report date: <YYYY-MM-DD>. Period: <first day> to <last trading day> (month-end closes).*

Copy this file to `docs/reports/monthly_<YYYY-MM>.md`, fill every `<...>`, delete these italic lines, and commit after the month-end close. The first report (November 2026) covers 2026-11-12 (day 0) to 2026-11-30.

## 1. Summary (three sentences)

<What the portfolio did, why, and what changed. Plain language. Example: "The portfolio fell 1.1% in November while the 55/45 benchmark fell 1.5%; Treasuries cushioned a weaker stock market and our six picks fell less than the market. We bought the second halves of Gentex, ITW and Mastercard under their buy lines. Nothing in any thesis changed.">

## 2. Performance

| | Month | Since inception (2026-11-12) |
|---|---|---|
| **Portfolio** (after costs) | <x.xx%> | <x.xx%> |
| 55% VTI / 45% IEF benchmark | <x.xx%> | <x.xx%> |
| **Difference** | <+x.xx pt> | <+x.xx pt> |
| US CPI + 4% (second benchmark, tracked not targeted) | <x.xx%> | <x.xx%> |
| Worst fall from peak so far (limit: -29.0%) | <x.xx%> | <x.xx%> |

**How the numbers are made:**
- Portfolio value = IBKR net liquidation at month-end close - excluded cash ($4,372, day-0 record). Day-0 value $996,128.
- Return = month-end value / previous month-end value - 1 (no outside cash flows; dividends stay inside).
- Benchmark: 55% VTI / 45% IEF from the same day-0 closes (VTI 372.62, IEF 90.21), rebalanced monthly to 55/45, total return (dividends reinvested). Same month-end closes as the portfolio.
- CPI + 4%: latest published CPI-U index (BLS, not seasonally adjusted) vs the day-0 index, plus 4% a year pro rata. CPI is published mid-month for the month before, so this line lags by about a month.
- Paper trading has no real market impact; fills and commissions are real IBKR paper figures.

## 3. Holdings at month-end

| Holding | Sleeve | Shares | Close | Value | Weight | Target now | Month return | Contribution (pt) |
|---|---|---|---|---|---|---|---|---|
| IEF | Treasuries | | | | | 42.75% | | |
| KMLM | Managed futures | | | | | 5.00% | | |
| GNTX | Quality | | | | | | | |
| EOG | Quality | | | | | | | |
| ITW | Quality | | | | | | | |
| INGR | Quality | | | | | | | |
| MA | Long-term growth | | | | | | | |
| CPRT | Long-term growth | | | | | | | |
| Dip slot (EHC/CL) | Quality | | | | | | | |
| VTI | Unbought stock money | | | | | | | |
| Cash | | | | | | | | |
| **Total** | | | | | **100%** | | | **<x.xx>** |

Contribution = weight at start of month x month return (approximate; adds up to the portfolio return within rounding).

**Biggest helper and biggest drag this month:** <ticker, why> / <ticker, why>.

## 4. Trades this month and why

| Date | Side | Ticker | Shares | Price | Reason (rule) |
|---|---|---|---|---|---|
| | | | | | <e.g. second half: under buy line $19.50 (decision 2026-11-18)> |

Commissions this month: $<x.xx>. Rebalance sheet: `docs/rebalance/rebalance_<date>.md` (committed before the first trade).

## 5. Staged buys and watch prices

| Holding | Bought so far | Next step | Condition | Price at month-end |
|---|---|---|---|---|
| GNTX | half / full | second half | at or below $19.50, or 2027-05-12 deadline | |
| EOG | half / full | second half | at or below $154.75, or deadline | |
| ITW | half / full | second half | at or below $291.97, or deadline | |
| INGR | half | second half | Feb 2027 guidance: 2027 adj. EPS $10+ | |
| MA | half / full | second half | at or below $660, or deadline | |
| CPRT | none / half / full | first / second half | checkpoint (Dec 1); then at or below $32.50, or deadline | |
| Dip slot | empty / EHC / CL | buy | EHC at or below ~$120, CL at or below $87 | EHC / CL |

## 6. Thesis check (one line each)

| Holding | News or results this month | Thesis intact? | What would prove it wrong (watch item) |
|---|---|---|---|
| GNTX | | yes / under review | |
| EOG | | | |
| ITW | | | |
| INGR | | | |
| MA | | | |
| CPRT | | | |

A broken thesis is the only reason to sell before a 12-18 month review (IPS). "Under review" means no buys (`--hold`) until decided.

## 7. IPS compliance

| Rule | Limit | Month-end | OK? |
|---|---|---|---|
| Largest stock | <= 12% | | |
| Largest sector | <= 20% | | |
| Stocks per sector | <= 2 | | |
| Stocks + VTI | 52.25% +/- 1 pt | | |
| Treasuries / managed futures | 42.75% / 5% +/- 1 pt | | |
| Leverage, shorting, options | none (options: insurance only, <= $5,000/yr) | | |
| Worst fall from peak | no deeper than -29% | | |
| Every trade logged with a reason | trade_log.csv | | |

## 8. What I learned / what I'd do differently

<One or two honest sentences. This is the part interviewers ask about.>

## 9. Next month

- <Dates: earnings, guidance, the next rebalance (first trading day).>
- <Open decisions.>
