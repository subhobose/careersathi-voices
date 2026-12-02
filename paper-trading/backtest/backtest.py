"""Backtest of the paper-trading rules in ../README.md on about a year of daily closes.

Paper simulation only. Option premiums are ESTIMATED with Black-Scholes, because free
historical option quotes are not available here. See results.md for the caveats.

Run: python3 backtest.py   (reads prices/*.csv, writes results.md and trades_*.csv)
"""
import csv, math, os, random, datetime as dt
from statistics import mean, pstdev

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["NVDA", "AAPL", "MSFT", "GOOGL", "META", "AMZN", "AMD", "TSLA", "AVGO"]
BENCH = "QQQ"
BUDGET = 100.0
RATE = 0.04            # risk-free rate for Black-Scholes
FEE = 0.65             # per-contract commission, typical US broker
VOL_WIN = 20           # trading days of realised vol used as the IV proxy

# ---------------------------------------------------------------- data
def load(t):
    rows = list(csv.DictReader(open(os.path.join(HERE, "prices", f"{t}.csv"))))
    return {r["date"]: float(r["close"]) for r in rows}

def calendar_and_prices():
    raw = {t: load(t) for t in NAMES + [BENCH]}
    days = sorted(raw[BENCH])
    px = {}
    for t, d in raw.items():
        last, series = None, []
        for day in days:                       # forward-fill the odd missing day
            last = d.get(day, last)
            series.append(last)
        px[t] = series
    return [dt.date.fromisoformat(d) for d in days], px

# ---------------------------------------------------------------- pricing
def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def bs(S, K, T, vol, kind):
    if T <= 0:
        return max(0.0, S - K) if kind == "call" else max(0.0, K - S)
    d1 = (math.log(S / K) + (RATE + vol * vol / 2) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    if kind == "call":
        return S * ncdf(d1) - K * math.exp(-RATE * T) * ncdf(d2)
    return K * math.exp(-RATE * T) * ncdf(-d2) - S * ncdf(-d1)

def half_spread(mid):
    # weekly mega-cap tech options: a few cents wide; wider in % terms when cheap
    return max(0.02, 0.04 * mid)

def strike_step(S):
    return 1.0 if S < 200 else (2.5 if S < 500 else 5.0)

def realised_vol(series, i):
    r = [math.log(series[j] / series[j - 1]) for j in range(i - VOL_WIN + 1, i + 1)]
    return pstdev(r) * math.sqrt(252)

def next_friday(d):
    ahead = (4 - d.weekday()) % 7
    return d + dt.timedelta(days=ahead or 7)

# ---------------------------------------------------------------- one trade
def pick_contract(S, kind, T, iv, target_otm, max_otm=0.15):
    """Start at the target moneyness and walk further out of the money until one
    contract costs <= $100 at the ask (README: cheapest sensible strike that fits)."""
    step = strike_step(S)
    sign = 1 if kind == "call" else -1
    K = round(S * (1 + sign * target_otm) / step) * step
    for _ in range(200):
        if abs(K / S - 1) > max_otm:           # too far out of the money: skip the day
            return None
        mid = bs(S, K, T, iv, kind)
        ask = mid + half_spread(mid)
        if ask * 100 + FEE <= BUDGET and mid >= 0.05:
            return K, ask
        if mid < 0.05:                          # lottery ticket: skip the day
            return None
        K += sign * step
    return None

def run_trade(days, px, iv_of, i, t, kind, cfg):
    S0 = px[t][i]
    exp = next_friday(days[i])
    T0 = (exp - days[i]).days / 365
    iv0 = iv_of(t, i, exp)
    c = pick_contract(S0, kind, T0, iv0, cfg["otm"], cfg.get("max_otm", 0.15))
    if c is None:
        return None
    K, ask = c
    n = max(1, int((BUDGET - 1e-9) // (ask * 100 + FEE)))
    cost = n * (ask * 100 + FEE)
    j = i
    while True:
        j += 1
        if j >= len(days):
            return None                         # not closed inside the data
        T = (exp - days[j]).days / 365
        last_day = j + 1 >= len(days) or days[j + 1] >= exp   # day before expiry
        if days[j] >= exp:                      # data skipped to expiry: settle at intrinsic
            mid, T = bs(px[t][j], K, 0, 0.3, kind), 0
        else:
            mid = bs(px[t][j], K, T, iv_of(t, j, exp), kind)
        bid = max(0.0, mid - half_spread(mid)) if mid > 0 else 0.0
        proceeds = n * (bid * 100 - (FEE if bid > 0 else 0))
        ret = proceeds / cost - 1
        if ret >= cfg["tp"] or ret <= -cfg["sl"] or last_day or T <= 0:
            return dict(date_open=days[i].isoformat(), date_close=days[j].isoformat(),
                        ticker=t, type=kind, spot=round(S0, 2), strike=K,
                        otm_pct=round(100 * (K / S0 - 1), 1), expiry=exp.isoformat(),
                        contracts=n, entry_ask=round(ask, 3), cost=round(cost, 2),
                        exit_bid=round(bid, 3), proceeds=round(proceeds, 2),
                        pnl=round(proceeds - cost, 2), ret=ret)

# ---------------------------------------------------------------- direction rules
def mom5(px, t, i):
    return px[t][i] / px[t][i - 5] - 1

def rule_momentum(px, i, rng):
    t = max(NAMES, key=lambda n: abs(mom5(px, n, i)))
    return t, "call" if mom5(px, t, i) > 0 else "put"

def rule_meanrev(px, i, rng):
    t = max(NAMES, key=lambda n: abs(mom5(px, n, i)))
    return t, "put" if mom5(px, t, i) > 0 else "call"

def rule_calls(px, i, rng):
    return max(NAMES, key=lambda n: mom5(px, n, i)), "call"

def rule_random(px, i, rng):
    return rng.choice(NAMES), rng.choice(["call", "put"])

RULES = {"momentum": rule_momentum, "mean_reversion": rule_meanrev,
         "always_calls": rule_calls, "random": rule_random}

BASE = dict(otm=0.0, tp=0.50, sl=0.50)
VARIANTS = {
    "base (ATM-first, +50/-50)": BASE,
    "5% OTM start, +50/-50": dict(BASE, otm=0.05),
    "+100/-50 exits": dict(BASE, tp=1.00),
    "no stops (hold to day before expiry)": dict(BASE, tp=99, sl=1.01),
    "skip day if strike >5% from price": dict(BASE, max_otm=0.05),
}

# ---------------------------------------------------------------- metrics
def stats(trades, n_days):
    if not trades:
        return {}
    pnl = [x["pnl"] for x in trades]
    cost = sum(x["cost"] for x in trades)
    cum, peak, dd = 0, 0, 0
    for x in sorted(trades, key=lambda x: x["date_close"]):
        cum += x["pnl"]; peak = max(peak, cum); dd = min(dd, cum - peak)
    rets = [x["ret"] for x in trades]
    sd = pstdev(rets) if len(rets) > 1 else 0
    return dict(trades=len(trades), skipped=n_days - len(trades), deployed=round(cost),
                pnl=round(sum(pnl)), ret_pct=round(100 * sum(pnl) / cost, 1),
                win_pct=round(100 * sum(p > 0 for p in pnl) / len(pnl)),
                max_dd=round(dd), near_zero_pct=round(100 * sum(r <= -0.9 for r in rets) / len(rets)),
                avg_trade_pct=round(100 * mean(rets), 1),
                median_trade_pct=round(100 * sorted(rets)[len(rets) // 2]),
                pnl_ex_best10=round(sum(sorted(pnl)[:-10])),
                t_stat=round(mean(rets) / (sd / math.sqrt(len(rets))), 2) if sd else 0)

def simulate(days, px, iv_of, rule, cfg, start, seed=0):
    rng = random.Random(seed)
    out = []
    for i in range(start, len(days) - 1):
        t, kind = RULES[rule](px, i, rng)
        tr = run_trade(days, px, iv_of, i, t, kind, cfg)
        if tr:
            out.append(tr)
    return out

def qqq_benchmark(days, px, start):
    q = px[BENCH]
    n = len(days) - 1 - start
    shares = sum(BUDGET / q[i] for i in range(start, len(days) - 1))
    dca_pnl = shares * q[-1] - BUDGET * n
    # same-holding-period comparison: buy $100 QQQ each day, sell 3 trading days later
    hold = [BUDGET * (q[min(i + 3, len(q) - 1)] / q[i] - 1) for i in range(start, len(days) - 1)]
    cum, peak, dd = 0, 0, 0
    for h in hold:
        cum += h; peak = max(peak, cum); dd = min(dd, cum - peak)
    return dict(days=n, deployed=round(BUDGET * n), dca_pnl=round(dca_pnl),
                dca_ret_pct=round(100 * dca_pnl / (BUDGET * n), 1),
                hold3_pnl=round(sum(hold)), hold3_win_pct=round(100 * sum(h > 0 for h in hold) / n),
                hold3_max_dd=round(dd))

# ---------------------------------------------------------------- main
def main():
    days, px = calendar_and_prices()
    start = VOL_WIN + 1
    n_days = len(days) - 1 - start
    rv = {t: [None] * len(days) for t in NAMES}
    for t in NAMES:
        for i in range(VOL_WIN, len(days)):
            rv[t][i] = realised_vol(px[t], i)

    # Big one-day moves (|move| > 7%) stand in for earnings and other scheduled news.
    # Real option prices know earnings dates and charge for the expected jump, then
    # collapse after it ('IV crush'). The event-aware model adds that: while an event
    # day is still ahead of expiry, implied variance includes the stock's average
    # event move; once it has passed, the extra drops out.
    events = {t: {} for t in NAMES}
    for t in NAMES:
        for i in range(1, len(days)):
            m = abs(px[t][i] / px[t][i - 1] - 1)
            if m > 0.07:
                events[t][i] = m
    avg_move = {t: (mean(events[t].values()) if events[t] else 0.0) for t in NAMES}

    def iv_factory(mult, event_aware=False):
        def iv(t, i, exp):
            base = max(0.20, mult * rv[t][i])
            if not event_aware:
                return base
            T = max((exp - days[i]).days, 1) / 365
            ahead = any(i < e and days[e] <= exp for e in events[t])
            if not ahead:
                return base
            return math.sqrt(base ** 2 + avg_move[t] ** 2 / T)
        return iv

    lines = ["# Backtest results", "",
             f"Data: daily closes {days[0]} to {days[-1]} ({len(days)} trading days); "
             f"trades opened {days[start]} to {days[-2]} ({n_days} days).",
             "Premiums: Black-Scholes, IV = 1.1 x 20-day realised vol (min 20%) plus, in the event-aware model, the stock's average big-move size while a >7% move day lies before expiry; "
             "half-spread max($0.02, 4% of mid), $0.65/contract fee. Exits checked on daily closes only.", ""]
    q = qqq_benchmark(days, px, start)
    lines += ["## QQQ benchmark", "",
              f"- $100 every day, held to {days[-1]}: deployed ${q['deployed']}, P&L **${q['dca_pnl']}** ({q['dca_ret_pct']}%).",
              f"- $100 every day, each held 3 trading days (same holding time as the options): "
              f"P&L ${q['hold3_pnl']}, win rate {q['hold3_win_pct']}%, worst drawdown ${q['hold3_max_dd']}.", ""]

    header = ("| rule | variant | trades | P&L $ | return on $ spent | win % | median trade | "
              "P&L without best 10 trades $ | worst drawdown $ | trades lost >=90% |")
    sep = "|" + "---|" * 10
    for label, iv in [("event-aware premiums (main result)", iv_factory(1.1, True)),
                      ("naive premiums (flat vol, no earnings pricing)", iv_factory(1.1))]:
        lines += [f"## Option rules: {label}", "", header, sep]
        for vname, cfg in VARIANTS.items():
            for rule in RULES:
                if rule == "random":
                    runs = [stats(simulate(days, px, iv, rule, cfg, start, seed=sd), n_days) for sd in range(200)]
                    pnls = sorted(r["pnl"] for r in runs)
                    s_ = {k: round(mean(r[k] for r in runs)) for k in runs[0]}
                    pnl_txt = f"{s_['pnl']} (90% of runs {pnls[10]} to {pnls[189]})"
                else:
                    tr = simulate(days, px, iv, rule, cfg, start)
                    s_ = stats(tr, n_days)
                    pnl_txt = str(s_["pnl"])
                    if vname.startswith("base") and label.startswith("event"):
                        with open(os.path.join(HERE, f"trades_{rule}.csv"), "w", newline="") as f:
                            w = csv.DictWriter(f, fieldnames=list(tr[0].keys()))
                            w.writeheader(); w.writerows(tr)
                lines.append(f"| {rule} | {vname} | {s_['trades']} | {pnl_txt} | {s_['ret_pct']}% | {s_['win_pct']} | "
                             f"{s_['median_trade_pct']}% | {s_['pnl_ex_best10']} | {s_['max_dd']} | {s_['near_zero_pct']}% |")
        lines.append("")
    iv = iv_factory(1.1, True)
    lines += ["## Sensitivity: how much the premium guess matters (base variant, event-aware)", "",
              "| rule | IV = 1.0x realised | IV = 1.1x | IV = 1.3x |", "|---|---|---|---|"]
    for rule in ["momentum", "mean_reversion", "always_calls"]:
        cells = []
        for m in (1.0, 1.1, 1.3):
            s = stats(simulate(days, px, iv_factory(m, True), rule, BASE, start), n_days)
            cells.append(f"${s['pnl']} ({s['ret_pct']}%)")
        lines.append(f"| {rule} | " + " | ".join(cells) + " |")

    # per-name / per-direction breakdown for momentum base
    tr = simulate(days, px, iv, "momentum", BASE, start)
    lines += ["", "## Momentum (base, event-aware) by name and direction", "", "| name | type | trades | P&L $ | win % |", "|---|---|---|---|---|"]
    groups = {}
    for x in tr:
        groups.setdefault((x["ticker"], x["type"]), []).append(x)
    for (t, k), g in sorted(groups.items(), key=lambda kv: sum(x["pnl"] for x in kv[1])):
        lines.append(f"| {t} | {k} | {len(g)} | {round(sum(x['pnl'] for x in g))} | {round(100*sum(x['pnl']>0 for x in g)/len(g))} |")
    exits = {"take-profit": sum(x["ret"] >= 0.5 for x in tr), "stop-loss": sum(x["ret"] <= -0.5 for x in tr)}
    exits["time exit"] = len(tr) - exits["take-profit"] - exits["stop-loss"]
    otm = [abs(x["otm_pct"]) for x in tr]
    lines += ["", f"Momentum exits: {exits}. Median strike distance from spot: {sorted(otm)[len(otm)//2]}%.", ""]

    open(os.path.join(HERE, "results.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
