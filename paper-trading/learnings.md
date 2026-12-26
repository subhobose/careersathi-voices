# Learnings

## 2026-12-01: backtest of the rules on one year of prices (see backtest/SUMMARY.md)
- No direction rule beat $100/day in QQQ after realistic option pricing. Momentum came closest (-4% vs QQQ -3%), and a random coin-flip did about as well.
- Why the rules lose: $100 only buys options about 5% away from the stock price. Those need a big move within days, so the typical trade loses about 90% and a few lucky earnings jumps pay for the rest.
- Time decay: a ~7-day option loses value every day the stock sits still, so being right slowly still loses.
- Earnings (IV crush): options get expensive before earnings and cheap right after. Flat-vol estimates ignore this and make the rules look like +100% winners; that result is false.
- The -50% stop does not protect much when checked once a day; it filled at about -90% on average.
- Always-calls lost most (-44%) in a year that ended in a tech sell-off. Mean reversion lost 21%.
- Names: momentum kept picking the most volatile stock (AMD in about a quarter of trades); the big wins and losses came from AMD, META, TSLA and AVGO.
- Candidate rule (not adopted, user decides): skip the day if the strike that fits $100 is more than 5% from the price. It halved worst drawdowns for every rule, but did not show a real edge.

## 2026-12-05: week 1 score (Dec 1-4; only 2 of 4 trading days traded, Dec 2-3 runs didn't happen)
- Score: $184.50 of paper money spent, worth $103.00 now: -$81.50 (-44%). Closed: NVDA 170 call, -$92.00 (expired near zero). Open: NVDA 120 put (Dec 11) marked at about $1.03 (mid of about 1.00/1.05 on OptionCharts, read Dec 5; quote time not shown, so treat as rough), +$10.50 on paper. Win rate: 0 of 1 closed trades. QQQ benchmark ($100 on Dec 1 at $667.28 and Dec 4 at $657.95, marked at the Dec 4 close $654.41 per Unusual Whales): -$2.47 (-1.2%).
- Chasing one big day failed: the call was bought after a +4% day, and NVDA then fell about 13% in three days. One day's move said nothing about the next three.
- Both trades were long shots: strikes about 7% and 13% from the price, the only ones $100 buys on NVDA. That needs a big move within days, the same pattern that lost money in the backtest.
- Missed runs matter: with Dec 2-3 skipped, the call missed its exit day and the benchmark only got 2 of 4 days. Score only counts days a trade was logged.
- Change for week 2 (picking direction): follow a trend only when the stock moved the same way on the last 2 trading days; after a single big day, prefer the name and direction with the steadier 2-day move. Still logged against QQQ the same way.

## 2026-12-09: both NVDA Dec 11 puts stopped out
- A +2.8% NVDA bounce sent the 115 and 116 puts (strikes ~10-13% below price, 2 days left) to the -50% stop: -$59.00 and -$46.50. Far out-of-the-money puts with little time left lose half their value on a small move against them.

## 2026-12-12: week 2 score (Dec 7-11; 5 trades, one each trading day)
- Score this week: $472.50 of paper money spent, worth $394.50 now: -$78.00 (-16.5%). Closed: NVDA 115 put -$59.00, NVDA 116 put -$46.50, TSLA 325 put -$28.50. Open, marked at the Dec 11 close (OptionCharts, read Dec 12, 15-min delayed): MSFT 420 put (Dec 16) at mid 1.73 (1.46/2.00), +$73.50; TSLA 302.5 put (Dec 18) at mid 0.79 (0.69/0.89), -$17.50. The week 1 NVDA 120 put closed Dec 7 at +$81.00.
- Total since Dec 1: $657.00 spent, worth $568.00: -$89.00 (-13.5%). Win rate: 1 of 5 closed trades (20%); counting open marks, 2 of 7 are ahead. QQQ benchmark ($100 on each of the 7 trade days at the logged entry prices, marked at the Dec 11 close $640.57 per OptionCharts): -$10.40 (-1.5%) total, -$3.75 (-0.8%) for week 2. Still well behind QQQ.
- The 2-day trend rule cut the weekly loss (-16.5% vs -44%) but did not make money: 3 of 5 trend trades lost, and the one big gain (MSFT) is still only on paper.
- Stacking hurt: the Dec 7 and Dec 8 NVDA puts were the same bet (same stock, direction and expiry), and one +2.8% bounce stopped both for -$105.50 together.
- Being right slowly still lost: TSLA fell about 3.7% while the 325 put was held (from $358.27 to $345.19), yet the put lost a third of its value to time decay because the strike was still about 6% away.
- Once-a-day checks miss the exits: MSFT was +49% at the Dec 11 check (held, just short of +50%) and +74% by the close. The Dec 15 run should apply the +50% rule to it first.
- Change for week 3 (picking): don't open a trade in a stock and direction that is already open in the ledger; take the next name that meets the 2-day rule, or skip the day if none does.

## 2026-12-19: week 3 score (Dec 14-18; 5 trades, one each trading day)
- Score this week: $436.50 of paper money spent, worth $182.00 now: -$254.50 (-58.3%). Closed: NVDA 138 call -$76.50, NVDA 110 put -$83.00, MSFT 390 put -$67.50, NVDA 142 call -$26.50. Open: MSFT 470 call (Dec 23) marked at the Dec 18 close mid 0.875 (0.80/0.95, OptionCharts, read Dec 19), -$1.00. Week 2's MSFT 420 put closed Dec 15 at +$75.50 and TSLA 302.5 put Dec 14 at -$76.00.
- Total since Dec 1: $1,093.50 spent, worth $693.50: -$400.00 (-36.6%). Win rate: 2 of 11 closed trades (18%). QQQ benchmark ($100 on each of the 12 trade days at the logged entry prices, marked at the Dec 18 close $677.90 per OptionCharts): +$52.37 (+4.4%) total, +$22.58 (+4.5%) for week 3. Week 3 is the worst week so far and the gap to QQQ grew.
- Ledger check: every nightly report from Dec 14 to 18 has its row, and every close they reported is filled in. Nothing is missing.
- The 2-day trend kept reversing the next day: the NVDA call (after 2 up days) and NVDA put (after 2 down days) were both stopped out by the opposite move, and the MSFT put lost to a +4.1% jump. In a choppy week, the trend rule picked the wrong side 4 times out of 4.
- Stops fill far past -50%: the NVDA 110 put and MSFT 390 put closed about 93% down, because a once-a-day check sees a long-shot option only after it has collapsed. The stop doesn't limit the loss on these strikes.
- The strikes $100 buys were 4% to 10% from the price (deltas 0.07 to 0.19): the same long shots the backtest warned about.
- Change for week 4 (picking): skip the day if the strike that fits $100 is more than 5% from the stock's price (the candidate rule from the Dec 1 backtest, which halved drawdowns). Still log a skipped day with its QQQ price, so the benchmark stays comparable.

## 2026-12-26: week 4 score (Dec 21-24; 4 trades, Dec 25 market holiday)
- Score this week: $332.00 of paper money spent, worth $133.00 now: -$199.00 (-59.9%). Closed: MSFT 485 call -$67.50, AMZN 277.5 call -$61.50, GOOGL 280 put -$50.50. Open: NVDA 148 call (Dec 30) marked at the Dec 24 close mid 0.71 (0.68/0.74, OptionCharts, read Dec 26), -$19.50. Week 3's MSFT 470 call closed Dec 21 at +$166.50, the biggest win so far.
- Total since Dec 1: $1,425.50 spent, worth $994.00: -$431.50 (-30.3%). Win rate: 3 of 15 closed trades (20%). QQQ benchmark ($100 on each of the 16 trade days at the logged entry prices, marked at the Dec 24 close $680.84 per OptionCharts): +$62.17 (+3.9%) total, +$4.37 (+1.1%) for week 4. Weeks 3 and 4 were both worse than -40%.
- The 5% rule bought closer strikes (2.4% to 4.4% away, deltas 0.11 to 0.23), yet all three closed trades hit the -50% stop the next day on moves of only 0.3% to 1.1% against them. Closer strikes cost more per point of move but still decay fast with 4 to 6 days left.
- Stops kept filling far past -50%: -78%, -63% and -88%, because one check a day sees the option only after it has dropped.
- Small trends failed: the GOOGL put (2-day drop of 0.08% then 0.73%) and the week 2 TSLA 302.5 put (0.3% then 0.77%) both lost. The one big winner, MSFT 470, followed two days of +4.1% and +2.6%.
- Change for week 5 (picking): count a 2-day trend only if the stock moved at least 1% the same way on each of the two days; skip the day and log its QQQ price if no name qualifies.
