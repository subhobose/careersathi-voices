"""Extra test: the same direction rules, but as a debit spread (buy a near-the-money
option, sell a further-out one of the same type and expiry, so the short leg is covered,
not naked). Net debit kept within the $100 budget. Event-aware premiums as in backtest.py."""
import backtest as b, math, random
from statistics import mean
days, px = b.calendar_and_prices(); start = b.VOL_WIN + 1; n = len(days) - 1 - start
rv = {t: [None] * len(days) for t in b.NAMES}
for t in b.NAMES:
    for i in range(b.VOL_WIN, len(days)): rv[t][i] = b.realised_vol(px[t], i)
ev = {t: {i for i in range(1, len(days)) if abs(px[t][i] / px[t][i - 1] - 1) > 0.07} for t in b.NAMES}
am = {t: mean(abs(px[t][i] / px[t][i - 1] - 1) for i in ev[t]) if ev[t] else 0 for t in b.NAMES}
def iv(t, i, exp):
    base = max(0.2, 1.1 * rv[t][i]); T = max((exp - days[i]).days, 1) / 365
    return math.sqrt(base ** 2 + am[t] ** 2 / T) if any(i < e and days[e] <= exp for e in ev[t]) else base
hs = b.half_spread
def spread_trade(i, t, kind, tp, sl):
    S = px[t][i]; exp = b.next_friday(days[i]); T = (exp - days[i]).days / 365; v = iv(t, i, exp)
    step = b.strike_step(S); sg = 1 if kind == "call" else -1
    K1 = round(S / step) * step
    best = None
    for w in range(1, 60):
        K2 = K1 + sg * w * step
        m1, m2 = b.bs(S, K1, T, v, kind), b.bs(S, K2, T, v, kind)
        debit = (m1 + hs(m1)) - max(0, m2 - hs(m2))
        if debit * 100 + 2 * b.FEE <= b.BUDGET: best = (K2, debit); break  # narrowest width that fits
    if best is None or abs(best[0] / S - 1) > 0.15: return None
    K2, debit = best; cost = debit * 100 + 2 * b.FEE
    j = i
    while True:
        j += 1
        if j >= len(days): return None
        Tj = max((exp - days[j]).days, 0) / 365; vj = iv(t, j, exp)
        m1, m2 = b.bs(px[t][j], K1, Tj, vj, kind), b.bs(px[t][j], K2, Tj, vj, kind)
        val = max(0, m1 - hs(m1)) - (m2 + hs(m2) if m2 > 0.01 else 0)
        proceeds = max(0, val) * 100 - (2 * b.FEE if val > 0 else 0)
        r = proceeds / cost - 1
        last = j + 1 >= len(days) or days[j + 1] >= exp
        if r >= tp or r <= -sl or last: return dict(pnl=proceeds - cost, ret=r, cost=cost, date_close=days[j].isoformat())
def run(rule, tp=0.5, sl=0.5, seed=0):
    rng = random.Random(seed); out = []
    for i in range(start, len(days) - 1):
        t, k = b.RULES[rule](px, i, rng)
        tr = spread_trade(i, t, k, tp, sl)
        if tr: out.append(tr)
    return out
if __name__ == "__main__":
    for tp, sl in [(0.5, 0.5), (1.0, 0.5)]:
        for rule in ["momentum", "mean_reversion", "always_calls"]:
            tr = run(rule, tp, sl); s = b.stats(tr, n)
            print(f"spread +{int(tp*100)}/-{int(sl*100)} {rule}: trades {s['trades']}, P&L ${s['pnl']} ({s['ret_pct']}%), win {s['win_pct']}%, median {s['median_trade_pct']}%, worst drawdown ${s['max_dd']}, lost>=90% {s['near_zero_pct']}%")
        rs = sorted(b.stats(run("random", tp, sl, seed=sd), n)["pnl"] for sd in range(100))
        print(f"spread +{int(tp*100)}/-{int(sl*100)} random: mean ${round(mean(rs))}, 90% of runs ${rs[5]} to ${rs[94]}")
