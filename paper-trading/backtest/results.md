# Backtest results

Data: daily closes 2025-11-28 to 2026-11-27 (251 trading days); trades opened 2025-12-30 to 2026-11-25 (229 days).
Premiums: Black-Scholes, IV = 1.1 x 20-day realised vol (min 20%) plus, in the event-aware model, the stock's average big-move size while a >7% move day lies before expiry; half-spread max($0.02, 4% of mid), $0.65/contract fee. Exits checked on daily closes only.

## QQQ benchmark

- $100 every day, held to 2026-11-27: deployed $22900, P&L **$-685** (-3.0%).
- $100 every day, each held 3 trading days (same holding time as the options): P&L $23, win rate 53%, worst drawdown $-53.

## Option rules: event-aware premiums (main result)

| rule | variant | trades | P&L $ | return on $ spent | win % | median trade | P&L without best 10 trades $ | worst drawdown $ | trades lost >=90% |
|---|---|---|---|---|---|---|---|---|---|
| momentum | base (ATM-first, +50/-50) | 168 | -556 | -4.0% | 22 | -90% | -7002 | -4142 | 50% |
| mean_reversion | base (ATM-first, +50/-50) | 176 | -3106 | -21.3% | 16 | -91% | -8825 | -3468 | 51% |
| always_calls | base (ATM-first, +50/-50) | 182 | -6505 | -43.9% | 15 | -90% | -9618 | -6505 | 49% |
| random | base (ATM-first, +50/-50) | 207 | -415 (90% of runs -4742 to 4186) | -2% | 21 | -86% | -7479 | -3483 | 45% |
| momentum | 5% OTM start, +50/-50 | 145 | -1449 | -12.1% | 17 | -94% | -7558 | -5080 | 57% |
| mean_reversion | 5% OTM start, +50/-50 | 157 | -5394 | -40.5% | 13 | -93% | -9486 | -5557 | 55% |
| always_calls | 5% OTM start, +50/-50 | 142 | -6680 | -55.7% | 11 | -93% | -8946 | -6680 | 55% |
| random | 5% OTM start, +50/-50 | 152 | -1894 (90% of runs -6633 to 5046) | -14% | 15 | -91% | -8583 | -4589 | 52% |
| momentum | +100/-50 exits | 168 | -1085 | -7.9% | 19 | -91% | -7531 | -4373 | 51% |
| mean_reversion | +100/-50 exits | 176 | -3609 | -24.8% | 14 | -93% | -9327 | -3970 | 52% |
| always_calls | +100/-50 exits | 182 | -6846 | -46.2% | 13 | -90% | -9959 | -6846 | 50% |
| random | +100/-50 exits | 207 | -216 (90% of runs -4628 to 4780) | -1% | 19 | -86% | -7493 | -3485 | 46% |
| momentum | no stops (hold to day before expiry) | 168 | -382 | -2.8% | 19 | -100% | -7777 | -4710 | 66% |
| mean_reversion | no stops (hold to day before expiry) | 176 | -5595 | -38.4% | 11 | -100% | -11193 | -6121 | 75% |
| always_calls | no stops (hold to day before expiry) | 182 | -7102 | -47.9% | 13 | -100% | -10893 | -7102 | 68% |
| random | no stops (hold to day before expiry) | 207 | 342 (90% of runs -4656 to 6448) | 2% | 18 | -100% | -8398 | -3981 | 64% |
| momentum | skip day if strike >5% from price | 88 | 2265 | 32.2% | 27 | -88% | -3811 | -1766 | 49% |
| mean_reversion | skip day if strike >5% from price | 89 | -705 | -9.9% | 17 | -96% | -4966 | -1481 | 55% |
| always_calls | skip day if strike >5% from price | 105 | -3288 | -40.0% | 15 | -88% | -5766 | -3487 | 48% |
| random | skip day if strike >5% from price | 139 | 2056 (90% of runs -2021 to 6557) | 19% | 24 | -87% | -4646 | -1915 | 48% |

## Option rules: naive premiums (flat vol, no earnings pricing)

| rule | variant | trades | P&L $ | return on $ spent | win % | median trade | P&L without best 10 trades $ | worst drawdown $ | trades lost >=90% |
|---|---|---|---|---|---|---|---|---|---|
| momentum | base (ATM-first, +50/-50) | 204 | 18235 | 108.2% | 25 | -88% | -3639 | -2424 | 49% |
| mean_reversion | base (ATM-first, +50/-50) | 208 | 11327 | 65.5% | 19 | -88% | -5727 | -2174 | 50% |
| always_calls | base (ATM-first, +50/-50) | 209 | 4656 | 27.3% | 18 | -88% | -8715 | -5328 | 48% |
| random | base (ATM-first, +50/-50) | 222 | 5155 (90% of runs -1792 to 14250) | 29% | 21 | -86% | -6705 | -2912 | 45% |
| momentum | 5% OTM start, +50/-50 | 181 | 32173 | 214.8% | 22 | -93% | -5141 | -2561 | 54% |
| mean_reversion | 5% OTM start, +50/-50 | 189 | 11867 | 74.0% | 16 | -92% | -8327 | -2753 | 52% |
| always_calls | 5% OTM start, +50/-50 | 168 | 19364 | 137.6% | 15 | -93% | -8500 | -4817 | 54% |
| random | 5% OTM start, +50/-50 | 166 | 6785 (90% of runs -4470 to 21649) | 48% | 16 | -91% | -8448 | -3756 | 51% |
| momentum | +100/-50 exits | 204 | 18593 | 110.3% | 23 | -90% | -3281 | -2655 | 50% |
| mean_reversion | +100/-50 exits | 208 | 10825 | 62.6% | 17 | -91% | -6229 | -2248 | 51% |
| always_calls | +100/-50 exits | 209 | 4846 | 28.5% | 16 | -88% | -8951 | -5744 | 49% |
| random | +100/-50 exits | 222 | 5625 (90% of runs -1366 to 14427) | 31% | 20 | -86% | -6607 | -2900 | 46% |
| momentum | no stops (hold to day before expiry) | 204 | 31236 | 185.3% | 26 | -100% | 3585 | -2993 | 61% |
| mean_reversion | no stops (hold to day before expiry) | 208 | 7647 | 44.2% | 14 | -100% | -8648 | -2854 | 74% |
| always_calls | no stops (hold to day before expiry) | 209 | 7437 | 43.7% | 16 | -100% | -9616 | -7073 | 67% |
| random | no stops (hold to day before expiry) | 222 | 10712 (90% of runs 950 to 21854) | 59% | 20 | -100% | -5908 | -3000 | 63% |
| momentum | skip day if strike >5% from price | 97 | 10647 | 136.0% | 30 | -88% | -3257 | -1766 | 47% |
| mean_reversion | skip day if strike >5% from price | 99 | 7611 | 95.5% | 19 | -96% | -4696 | -998 | 56% |
| always_calls | skip day if strike >5% from price | 115 | 5408 | 60.0% | 17 | -87% | -5715 | -3478 | 46% |
| random | skip day if strike >5% from price | 146 | 5545 (90% of runs -629 to 13709) | 48% | 24 | -87% | -4280 | -1802 | 48% |

## Sensitivity: how much the premium guess matters (base variant, event-aware)

| rule | IV = 1.0x realised | IV = 1.1x | IV = 1.3x |
|---|---|---|---|
| momentum | $941 (6.6%) | $-556 (-4.0%) | $-3641 (-27.1%) |
| mean_reversion | $-1762 (-11.8%) | $-3106 (-21.3%) | $-6523 (-47.6%) |
| always_calls | $-5552 (-36.9%) | $-6505 (-43.9%) | $-7793 (-54.4%) |

## Momentum (base, event-aware) by name and direction

| name | type | trades | P&L $ | win % |
|---|---|---|---|---|
| AMD | call | 29 | -1104 | 28 |
| META | call | 8 | -624 | 0 |
| TSLA | put | 14 | -588 | 7 |
| AMZN | call | 7 | -501 | 0 |
| GOOGL | put | 7 | -445 | 0 |
| MSFT | call | 6 | -408 | 0 |
| TSLA | call | 8 | -386 | 12 |
| AAPL | call | 4 | -256 | 0 |
| AAPL | put | 3 | -256 | 0 |
| NVDA | call | 7 | -252 | 29 |
| AVGO | put | 11 | -185 | 36 |
| NVDA | put | 9 | -27 | 22 |
| MSFT | put | 4 | 401 | 75 |
| GOOGL | call | 4 | 497 | 50 |
| AVGO | call | 10 | 498 | 30 |
| AMD | put | 12 | 631 | 17 |
| AMZN | put | 8 | 849 | 62 |
| META | put | 17 | 1600 | 24 |

Momentum exits: {'take-profit': 30, 'stop-loss': 127, 'time exit': 11}. Median strike distance from spot: 4.9%.

