# Backtest summary (run 2026-12-01)

Paper simulation only. One year of daily closes, Nov 28, 2025 to Nov 27, 2026, read from
Yahoo Finance history pages (prices/*.csv; `src` v = verbatim page text, s = page summary
cross-checked against verbatim windows with zero mismatches). Option prices are ESTIMATED
with Black-Scholes; no real option quotes were available.

## Headline (event-aware premiums, base rules: $100/day, ~7-day expiry, +50%/-50% exits)

| rule | P&L over 229 days | median trade | trades that lost 90%+ |
|---|---|---|---|
| QQQ, $100/day held to the end | -$685 (-3.0%) | n/a | n/a |
| momentum | -$556 (-4.0%) | -90% | 50% |
| random (200 runs) | -$415 avg (90% of runs -$4,742 to +$4,186) | -86% | 45% |
| mean reversion | -$3,106 (-21%) | -91% | 51% |
| always calls | -$6,505 (-44%) | -90% | 49% |

- No rule beat QQQ by more than luck would explain. Momentum was the least bad, but sits
  inside the random rule's range.
- With naive flat-vol pricing every rule looks hugely profitable (+$5k to +$32k). That is an
  artefact: nearly all of it comes from ~10 cheap options bought just before earnings jumps
  that real markets would have priced much higher. Without the best 10 trades every rule loses.
- The -50% stop, checked once a day, filled at about -90% on average.
- Variant worth testing live: skip the day if the cheapest strike under $100 is more than 5%
  from the stock price. It halved the worst drawdown for every rule, but the P&L gain is
  shared by the random rule, so it is a risk control, not an edge.
- Debit spreads (spread_test.py) almost never fit inside $100 on these share prices.

Files: backtest.py (main), results.md (full tables), trades_*.csv (momentum, mean reversion,
always calls; event-aware base), spread_test.py + spread_results.txt, prices/.

Known biases: closes only (no intraday stops or targets), no volatility skew, a single year
that ended in a sharp tech sell-off, earnings dates proxied by >7% move days.
