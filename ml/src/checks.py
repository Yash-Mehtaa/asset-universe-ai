# Names that must stay: DB, the function name main, and every table and column name. Names that can change: R, c, o, t, a, b, d, e, f, g, k, m, n, p, q, r, s, u, v, x, y, z, the loop variables.
import sqlite3, os, json
import numpy as np, pandas as pd

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
o = []


def ck(n, ok, d):
    o.append(f"{'PASS' if ok else 'FAIL'}  {n}: {d}")


def rsi(x):
    d = x.diff()
    a = d.clip(lower=0).rolling(14).mean()
    b = (-d).clip(lower=0).rolling(14).mean()
    return np.where((a == 0) & (b == 0), 50.0, np.where(b == 0, 100.0, 100 - 100 / (1 + a / b)))


def main():
    c = sqlite3.connect(DB)
    g = np.random.default_rng(0)
    e = 0.0
    for s in ["AAPL", "SPY", "BTC"]:
        p = pd.read_sql("SELECT price_date, close, volume FROM daily_prices WHERE asset_id = (SELECT asset_id FROM assets WHERE symbol = ?) ORDER BY price_date", c, params=(s,)).set_index("price_date")
        f = pd.read_sql("SELECT * FROM features WHERE asset_id = (SELECT asset_id FROM assets WHERE symbol = ?)", c, params=(s,)).set_index("price_date")
        for t in g.choice(f.index[:-5], 40, replace=False):
            q = p.loc[:t]
            r = q.close.pct_change()
            av = q.volume.rolling(20).mean().iloc[-1]
            m = {"ret_1d": r.iloc[-1], "ret_5d": q.close.iloc[-1] / q.close.iloc[-6] - 1, "ret_20d": q.close.iloc[-1] / q.close.iloc[-21] - 1, "ret_60d": q.close.iloc[-1] / q.close.iloc[-61] - 1,
                 "ma_ratio": q.close.iloc[-5:].mean() / q.close.iloc[-20:].mean() - 1, "vol_20": r.iloc[-20:].std(ddof=0), "rsi_14": rsi(q.close)[-1],
                 "vol_chg": q.volume.iloc[-1] / av - 1 if av > 0 else 0.0, "dist_hi_60": q.close.iloc[-1] / q.close.iloc[-60:].max() - 1}
            e = max(e, max(abs(f.loc[t, k] - v) for k, v in m.items()))
    ck("features use only past data", e < 1e-9, f"recomputed 9 features from prices cut at each date for 120 sample rows, max difference {e:.2e}")
    d = pd.read_sql("SELECT f.asset_id, f.price_date, f.up_5d, f.fwd_ret_5d, p.close FROM features f JOIN daily_prices p USING (asset_id, price_date) ORDER BY f.asset_id, f.price_date", c)
    d["c5"] = d.groupby("asset_id").close.shift(-5)
    d = d[d.c5.notna()]
    ck("labels look 5 trading days ahead", int(((d.c5 > d.close).astype(int) != d.up_5d).sum()) == 0 and float((d.c5 / d.close - 1 - d.fwd_ret_5d).abs().max()) < 1e-12, f"{len(d)} labeled rows match close 5 rows later")
    u = sorted(pd.read_sql("SELECT DISTINCT price_date FROM daily_prices", c).price_date)
    z = pd.read_sql("SELECT DISTINCT fold, train_end, test_start, test_end FROM model_runs", c)
    gap = [u.index(a) - u.index(b) for a, b in zip(z.test_start, z.train_end)]
    ck("walk forward has an embargo", min(gap) > 5 and all(z.train_end < z.test_start), f"{len(z)} folds, smallest gap between last train date and first test date is {min(gap)} trading days")
    a = pd.read_sql("SELECT a.agent_id, a.name, b.total_ret, b.sharpe, b.max_dd FROM backtest_results b JOIN agents a USING (agent_id)", c)
    e = 0.0
    for _, w in a.iterrows():
        v = pd.read_sql("SELECT total_value FROM performance_snapshots WHERE agent_id = ? ORDER BY snap_date", c, params=(int(w.agent_id),)).total_value.to_numpy()
        r = np.diff(v) / v[:-1]
        x = [v[-1] / 10000 - 1, r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else np.nan, (v / np.maximum.accumulate(v) - 1).min()]
        e = max(e, abs(x[0] - w.total_ret), abs(x[2] - w.max_dd), abs(x[1] - w.sharpe) if x[1] == x[1] else 0)
    ck("SQL backtest metrics match numpy", e < 1e-9, f"{len(a)} agents, total return, Sharpe and max drawdown, max difference {e:.2e}")
    e, n, mc = 0.0, 0, 1e9
    px = pd.read_sql("SELECT asset_id, price_date, close FROM daily_prices", c).set_index(["asset_id", "price_date"]).close
    end = pd.read_sql("SELECT MAX(snap_date) AS d FROM performance_snapshots", c).d[0]
    for _, w in a.iterrows():
        t = pd.read_sql("SELECT asset_id, side, quantity, notional FROM trades WHERE agent_id = ?", c, params=(int(w.agent_id),))
        cash = 10000 - t.loc[t.side == "buy", "notional"].sum() + t.loc[t.side == "sell", "notional"].sum()
        q = t.assign(s=np.where(t.side == "buy", t.quantity, -t.quantity)).groupby("asset_id").s.sum()
        s = pd.read_sql("SELECT cash, total_value, snap_date FROM performance_snapshots WHERE agent_id = ? ORDER BY snap_date", c, params=(int(w.agent_id),))
        tv = cash + sum(qq * px[(i, s.snap_date.iloc[-1])] for i, qq in q.items() if qq > 1e-9)
        h = pd.read_sql("SELECT asset_id, quantity FROM holdings WHERE agent_id = ?", c, params=(int(w.agent_id),)).set_index("asset_id").quantity
        e = max(e, abs(tv - s.total_value.iloc[-1]) / s.total_value.iloc[-1], abs(cash - s.cash.iloc[-1]) / s.total_value.iloc[-1], float((q[q > 1e-9] - h.reindex(q[q > 1e-9].index).fillna(0)).abs().max()) if (q > 1e-9).any() else 0)
        mc = min(mc, s.cash.min(), float(q.min()))
        n += len(t)
    ck("trades replay to the final portfolio", e < 1e-6 and mc > -1e-6, f"{len(a)} agents and {n} trades rebuilt cash and positions, largest relative gap {e:.2e}, lowest cash or position {mc:.4f}")
    k = sqlite3.connect(":memory:")
    k.executescript(open(os.path.join(R, "sql", "schema.sql")).read())
    k.execute("INSERT INTO assets (symbol, src_symbol, asset_type, name) VALUES ('SPY', 'SPY', 'etf', 'x')")
    k.executemany("INSERT INTO daily_prices VALUES (1, ?, ?, ?, ?, ?, 100)", [(f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}", 100 * 1.01 ** i, 101 * 1.01 ** i, 99 * 1.01 ** i, 100 * 1.01 ** i) for i in range(80)])
    k.executescript(open(os.path.join(R, "sql", "features.sql")).read())
    r = k.execute("SELECT ret_1d, ret_5d, ret_20d, ret_60d, ma_ratio, vol_20, rsi_14, dist_hi_60, up_5d FROM features WHERE price_date = '2020-03-15'").fetchone()
    i = 70
    h = [0.01, 1.01 ** 5 - 1, 1.01 ** 20 - 1, 1.01 ** 60 - 1, np.mean([1.01 ** (i - j) for j in range(5)]) / np.mean([1.01 ** (i - j) for j in range(20)]) - 1, 0.0, 100.0, 0.0, 1]
    ck("features match a hand worked example", max(abs(a - b) for a, b in zip(r, h)) < 1e-6, "a series growing 1% a day gives return 0.01, 5 and 20 and 60 day returns 1.01 to the power 5, 20, 60 minus 1, zero volatility, RSI 100, no drop from the high")
    t = pd.read_csv(os.path.join(R, "results", "tuning.csv"))
    u = t[(t.strategy == "ml_signal") & (t.task == "up_5d")]
    pk = int(u.loc[u.sharpe_dev.idxmax(), "value"])
    sp = pd.read_sql("SELECT name, part, sharpe FROM v_split_perf WHERE name = 'ml_wide'", c).set_index("part").sharpe
    tn = json.loads(pd.read_sql("SELECT s.params FROM strategies s JOIN agents a USING (agent_id) WHERE a.name = 'ml_wide'", c).params[0])["top_n"]
    r = u[u.value == pk].iloc[0]
    e = max(abs(sp["dev"] - r.sharpe_dev), abs(sp["test"] - r.sharpe_test))
    ck("ML setting was picked on the development years only", tn == pk and e < 1e-9, f"top_n {pk} has the best 2010 to 2013 Sharpe of the 4 tried and is the ml_wide setting, and SQL gives the same 2010 to 2013 and 2014 to 2017 Sharpe as the tuning script, max difference {e:.2e}")
    open(os.path.join(R, "results", "checks.txt"), "w").write("\n".join(o) + "\n")
    print("\n".join(o))
    if any(x.startswith("FAIL") for x in o):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
