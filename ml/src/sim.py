# Names that must stay: DB, START, END, CAP, K, AG, the function names main and run, and every table and column name. Names that can change: R, W, the other local names.
import sqlite3, os, sys, json
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strategies import get_strategy
from risk import validate_and_size, ValidatedTrade

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
START = "2010-01-04"
END = "2017-10-30"
CAP = 10000.0
K = {"momentum": "min_change_pct", "trend_following": "min_trend_pct", "risk_parity": "max_position_weight", "ml_signal": "top_n", "ml_wide": "top_n"}
B = [
    ("short_term", "momentum", 1, None), ("mid_term", "trend_following", 1, None), ("long_term", "risk_parity", 5, None),
    ("ml_signal", "ml_signal", 5, "up_5d"), ("ml_relative", "ml_signal", 5, "rel_up_5d"),
    ("ml_wide", "ml_wide", 5, "up_5d"),
]
AG = [(n, t, c, "agent", "base", 1, 0, k) for n, t, c, k in B]
AG += [("equal_weight", "equal_weight", 5, "benchmark", "base", 1, 0, None), ("buy_hold_spy", "buy_hold", 1, "benchmark", "base", 0, 0, None)]
AG += [(n + "_reviewed", t, c, "agent", "base", 1, 1, k) for n, t, c, k in B]
AG += [(n + "_lag0", t, c, "agent", "lag0", 0, 0, k) for n, t, c, k in B]
AG += [("short_term_weekly", "momentum", 5, "agent", "weekly", 1, 0, None), ("mid_term_weekly", "trend_following", 5, "agent", "weekly", 1, 0, None)]
AG += [(n + "_nocrypto", t, c, "agent", "nocrypto", 1, 0, k) for n, t, c, k in B]
AG += [("equal_weight_nocrypto", "equal_weight", 5, "benchmark", "nocrypto", 1, 0, None)]


class W:
    def __init__(s, c):
        a = pd.read_sql("SELECT asset_id, symbol, asset_type FROM assets ORDER BY asset_id", c)
        p = pd.read_sql("SELECT asset_id, price_date, close FROM daily_prices", c).pivot(index="price_date", columns="asset_id", values="close").reindex(columns=a.asset_id)
        s.u = list(p.index)
        s.P = p.to_numpy()
        s.n = len(a)
        s.sy = list(a.symbol)
        s.ty = list(a.asset_type)
        s.id = list(a.asset_id)
        s.ix = {x: j for j, x in enumerate(s.sy)}
        s.i0 = s.u.index(START)
        s.i1 = s.u.index(END)
        k = pd.to_datetime(pd.Series(s.u)).dt.isocalendar()
        m = (k.year * 100 + k.week).to_numpy()
        s.fri = np.r_[m[1:] != m[:-1], True]
        s.PR = {}
        s.RUN = {}
        for t in ["up_5d", "rel_up_5d"]:
            q = pd.read_sql("SELECT p.asset_id, p.price_date, p.prob_up, p.run_id FROM predictions p JOIN model_runs m USING (run_id) WHERE m.model_name = 'ml_signal' AND m.task = ?", c, params=(t,))
            s.PR[t] = q.pivot(index="price_date", columns="asset_id", values="prob_up").reindex(index=s.u, columns=a.asset_id).to_numpy()
            s.RUN[t] = dict(zip(q.price_date, q.run_id))
        s.f = {}

    def fr(s, i, j, t):
        k = (i, j, t)
        if k not in s.f:
            x = {"close": [s.P[i - 1, j], s.P[i, j]]}
            if t:
                x["p_up"] = [np.nan, s.PR[t][i, j]]
            s.f[k] = pd.DataFrame(x)
        return s.f[k]

    def hist(s, i, t, xc=False):
        return {f"{s.sy[j]}|{s.ty[j]}": s.fr(i, j, t) for j in range(s.n)
                if not (xc and s.ty[j] == "crypto") and s.P[i, j] == s.P[i, j] and s.P[i - 1, j] == s.P[i - 1, j] and (t is None or s.PR[t][i, j] == s.PR[t][i, j])}


def shp(v):
    r = np.diff(v) / np.array(v[:-1])
    return float(r.mean() / r.std() * np.sqrt(252)) if len(r) >= 20 and r.std() > 0 else float("nan")


def run(w, tp, par, cd, lg, i0, i1, t=None, rv=False, lo=False, xc=False):
    st = get_strategy(tp, par) if tp != "buy_hold" else None
    cash = CAP
    q = np.zeros(w.n)
    ac = np.zeros(w.n)
    pend = None
    v, tr, sn, dc = [], [], [], []
    hs = [(w.u[i0], tp, dict(st.params) if st else {}, "start", None)]
    pk, last = CAP, -99

    def ex(sg, sd, i):
        nonlocal cash
        pr = w.P[i]
        h = {w.sy[j]: {"quantity": q[j], "price": pr[j]} for j in range(w.n) if q[j] > 1e-9}
        pv = cash + float(np.nansum(q * pr))
        px = {w.sy[j]: float(pr[j]) for j in range(w.n) if pr[j] == pr[j]}
        ap, _ = validate_and_size(sg, pv, cash, h, px)
        for x in ap:
            j = w.ix[x.symbol]
            if x.side == "buy":
                cash -= x.notional
                ac[j] = (ac[j] * q[j] + x.price * x.quantity) / (q[j] + x.quantity)
                q[j] += x.quantity
                rp = None
            else:
                rp = (x.price - ac[j]) * x.quantity
                cash += x.notional
                q[j] -= x.quantity
                if q[j] < 1e-9:
                    q[j], ac[j] = 0.0, 0.0
            if lo:
                tr.append((w.id[j], sd, w.u[i], x.side, x.quantity, x.price, x.notional, rp, x.rationale, w.RUN[t].get(sd) if t else None))

    for i in range(i0, i1 + 1):
        if tp == "buy_hold":
            if i == i0:
                j = w.ix["SPY"]
                x = ValidatedTrade("SPY", "etf", "buy", cash / w.P[i, j], float(w.P[i, j]), cash, "Buy and hold SPY benchmark.")
                cash, q[j], ac[j] = 0.0, x.quantity, x.price
                if lo:
                    tr.append((w.id[j], w.u[i], w.u[i], "buy", x.quantity, x.price, x.notional, None, x.rationale, None))
        else:
            if pend:
                ex(pend[0], pend[1], i)
                pend = None
            if (cd == 1 or w.fri[i]) and i > i0:
                pr = w.P[i]
                pv = cash + float(np.nansum(q * pr))
                cw = {w.sy[j]: q[j] * pr[j] / pv for j in range(w.n) if q[j] > 1e-9}
                sg = st.generate_signals(w.hist(i, t, xc), cw)
                if sg:
                    if lg == 0:
                        ex(sg, w.u[i], i)
                    else:
                        pend = (sg, w.u[i])
        pv = cash + float(np.nansum(q * w.P[i]))
        v.append(pv)
        pk = max(pk, pv)
        if lo:
            sn.append((w.u[i], cash, pv - cash, pv, pv / CAP - 1))
        sc = (i - i0) % 63 == 62
        if rv and (sc or (pv / pk - 1 < -0.15 and i - last >= 10)):
            tg = "scheduled" if sc else "emergency"
            last = i
            j0 = max(i0, i - 125)
            key = K[tp]
            b = st.params[key]
            cs = sorted({b} | {int(round(b * f)) if isinstance(b, int) else round(b * f, 4) for f in (0.7, 1.3)})
            sh = {x: shp(run(w, tp, {**st.params, key: x}, cd, lg, j0, i, t, False, False, xc)[0]) for x in cs}
            bs = max(cs, key=lambda x: (sh[x] if sh[x] == sh[x] else -9.0, x == b))
            act = "tune" if bs != b else "keep"
            tr63 = v[-1] / v[-64] - 1 if len(v) > 63 else None
            br63 = float(w.P[i, w.ix["SPY"]] / w.P[i - 63, w.ix["SPY"]] - 1) if i - 63 >= 0 else None
            why = f"{tg} review. Replayed {key} over the last {i - j0 + 1} days with Sharpe " + ", ".join(f"{x}: {sh[x]:.2f}" for x in cs) + f". Kept {b}." if act == "keep" else \
                  f"{tg} review. Replayed {key} over the last {i - j0 + 1} days with Sharpe " + ", ".join(f"{x}: {sh[x]:.2f}" for x in cs) + f". Changed {b} to {bs}, within the 30% cap."
            dc.append((w.u[i], act, tr63, br63, why, json.dumps({key: bs}), json.dumps({key: bs}) if act == "tune" else None, None))
            if act == "tune":
                st.params[key] = bs
                hs.append((w.u[i], tp, dict(st.params), tg, len(dc) - 1))
    return v, tr, sn, dc, hs, q, ac, st


def save(c, w, a, r):
    n, tp, cd, ro, va, lg, rv, t = a
    ai = c.execute("INSERT INTO agents (name, role, variant, exec_lag, cadence_days, reviewed, starting_capital) VALUES (?,?,?,?,?,?,?)", (n, ro, va, lg, cd, rv, CAP)).lastrowid
    ids = [c.execute("INSERT INTO decisions (agent_id, review_date, action, trailing_ret, bench_ret, reasoning, proposed, applied, rejected_reason) VALUES (?,?,?,?,?,?,?,?,?)", (ai,) + d).lastrowid for d in r[3]]
    for dt, x, pa, tg, k in r[4]:
        c.execute("INSERT INTO strategy_history (agent_id, template, params, changed_on, triggered_by, decision_id) VALUES (?,?,?,?,?,?)", (ai, x, json.dumps(pa), dt, tg, ids[k] if k is not None else None))
    c.execute("INSERT INTO strategies VALUES (?,?,?,?)", (ai, tp, json.dumps(r[7].params if r[7] else {}), len(r[4])))
    c.executemany("INSERT INTO trades (agent_id, asset_id, signal_date, trade_date, side, quantity, price, notional, realized_pnl, rationale, run_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)", [(ai,) + x for x in r[1]])
    c.executemany("INSERT INTO performance_snapshots VALUES (?,?,?,?,?,?)", [(ai,) + x for x in r[2]])
    c.executemany("INSERT INTO holdings VALUES (?,?,?,?)", [(ai, w.id[j], float(r[5][j]), float(r[6][j])) for j in range(w.n) if r[5][j] > 1e-9])


def main():
    c = sqlite3.connect(DB)
    c.executescript("PRAGMA foreign_keys = ON; DELETE FROM backtest_results; DELETE FROM holdings; DELETE FROM performance_snapshots; DELETE FROM trades; DELETE FROM strategy_history; DELETE FROM decisions; DELETE FROM strategies; DELETE FROM agents;")
    c.executescript(open(os.path.join(R, "sql", "views.sql")).read())
    w = W(c)
    for a in AG:
        r = run(w, a[1], {}, a[2], a[5], w.i0, w.i1, a[7], bool(a[6]), True, a[4] == "nocrypto")
        save(c, w, a, r)
        c.commit()
        print(a[0], round(r[0][-1], 2), len(r[1]), "trades", len(r[3]), "reviews", flush=True)
    c.execute("INSERT INTO backtest_results (agent_id, start_date, end_date, n_days, total_ret, ann_ret, sharpe, max_dd, win_rate, n_trades, turnover) SELECT agent_id, start_date, end_date, n_days, total_ret, ann_ret, sharpe, max_dd, win_rate, n_trades, turnover FROM v_agent_perf")
    c.commit()
    c.close()


if __name__ == "__main__":
    main()
