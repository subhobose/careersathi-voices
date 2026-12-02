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
