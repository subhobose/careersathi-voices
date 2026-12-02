# Paper trading: short-dated tech options

Paper only. No real money, no real orders, ever.

Rules (set 2026-12-01):
- Budget: $100 of paper money per US trading day.
- Universe: large US tech stocks (NVDA, AAPL, MSFT, GOOGL, META, AMZN, AMD, TSLA, AVGO).
- Instruments: buy-to-open calls or puts expiring within ~7 days. No selling naked options.
- If one contract costs more than $100, buy the cheapest sensible strike that fits, or skip the day and note it.
- Exits: close at +50% gain, -50% loss, or on the day before expiry, whichever first. Expired worthless = exit_premium 0.
- Prices: use real quoted option premiums (mid of bid/ask) from a public quote page at the time of the run.
- Benchmark: $100/day into QQQ at the same time.
- Learn: weekly, note what worked in learnings.md and adjust the rule for picking direction.
