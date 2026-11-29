# Names that must stay: DB, NB, BL, the function name main, and every table and column name. Names that can change: R, c, g, k, n, o, p, q, r, s, x, y, the loop variables.
import sqlite3, os
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
NB = 500
BL = 20
g = np.random.default_rng(0)


def pick(n):
    s = g.integers(0, n - BL + 1, size=(n + BL - 1) // BL)
    return (s[:, None] + np.arange(BL)).ravel()[:n]


def sh(r):
    return r.mean() / r.std() * np.sqrt(252)


def ci(x):
    return np.percentile(x, 2.5), np.percentile(x, 97.5)


def main():
    c = sqlite3.connect(DB)
    o = []
    for t in ["up_5d", "rel_up_5d"]:
        for k in ["ml_signal", "logreg", "rf", "gb"]:
            d = pd.read_sql("SELECT p.price_date, p.prob_up, p.actual_up, f.fwd_ret_5d FROM predictions p JOIN model_runs m USING (run_id) JOIN features f ON f.asset_id = p.asset_id AND f.price_date = p.price_date WHERE m.task = ? AND m.model_name = ? AND m.feature_set = 'all' ORDER BY p.price_date", c, params=(t, k))
            u = d.price_date.unique()
            ix = [np.where(d.price_date.to_numpy() == x)[0] for x in u]
            s = np.array([spearmanr(d.prob_up.iloc[i], d.fwd_ret_5d.iloc[i])[0] if len(i) >= 5 else np.nan for i in ix])
            s = s[~np.isnan(s)]
            a, b = [], []
            for _ in range(NB):
                r = np.concatenate([ix[j] for j in pick(len(u))])
                a.append(roc_auc_score(d.actual_up.iloc[r], d.prob_up.iloc[r]))
                b.append(s[pick(len(s))].mean())
            o.append((t, k, roc_auc_score(d.actual_up, d.prob_up), *ci(a), float(np.mean(np.array(a) > 0.5)), s.mean(), *ci(b)))
    pd.DataFrame(o, columns=["task", "model", "auc", "auc_lo", "auc_hi", "p_auc_above_half", "ic", "ic_lo", "ic_hi"]).to_csv(os.path.join(R, "results", "model_ci.csv"), index=False)
    v = pd.read_sql("SELECT a.name, d.snap_date, d.r FROM v_agent_daily d JOIN agents a USING (agent_id) WHERE d.r IS NOT NULL", c).pivot(index="snap_date", columns="name", values="r")
    P = [("ml_relative", "equal_weight"), ("ml_signal", "equal_weight"), ("ml_relative", "long_term"), ("ml_signal", "long_term"), ("long_term", "equal_weight"),
         ("short_term", "equal_weight"), ("mid_term", "equal_weight"), ("short_term_lag0", "short_term"), ("mid_term_lag0", "mid_term"),
         ("short_term_reviewed", "short_term"), ("mid_term_reviewed", "mid_term"), ("long_term_reviewed", "long_term"), ("ml_signal_reviewed", "ml_signal"), ("ml_relative_reviewed", "ml_relative"),
         ("ml_relative_nocrypto", "equal_weight_nocrypto"), ("ml_signal_nocrypto", "equal_weight_nocrypto"),
         ("ml_wide", "equal_weight"), ("ml_wide", "long_term"), ("ml_wide", "mid_term"), ("ml_wide", "short_term"), ("ml_wide_reviewed", "ml_wide"), ("ml_wide_nocrypto", "equal_weight_nocrypto")]
    q = []
    for m, u in [("all", v), ("test", v[v.index >= "2014-01-01"])]:
        for x, y in P if m == "all" else [p for p in P if p[0] == "ml_wide"]:
            r1, r2 = u[x].to_numpy(), u[y].to_numpy()
            z = [sh(r1[i]) - sh(r2[i]) for i in (pick(len(r1)) for _ in range(NB))]
            q.append((x, y, m, sh(r1), sh(r2), sh(r1) - sh(r2), *ci(z), float(np.mean(np.array(z) > 0))))
    pd.DataFrame(q, columns=["a", "b", "window", "sharpe_a", "sharpe_b", "diff", "lo", "hi", "p_diff_above_zero"]).to_csv(os.path.join(R, "results", "strategy_ci.csv"), index=False)
    print(pd.read_csv(os.path.join(R, "results", "model_ci.csv")).round(4).to_string(index=False))
    print(pd.read_csv(os.path.join(R, "results", "strategy_ci.csv")).round(3).to_string(index=False))
    c.close()


if __name__ == "__main__":
    main()
