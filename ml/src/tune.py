# Names that must stay: DB, the function name main, the strategy template names, and every table and column name. Names that can change: R, c, w, o, t, n, g, v, r, k, d, x, z, the loop variables.
import sqlite3, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
SPLIT = "2014-01-01"
C = [("ml_signal", "up_5d", "top_n", n) for n in [5, 10, 15, 20]] + [("ml_signal", "rel_up_5d", "top_n", n) for n in [5, 10, 15, 20]] + [("ml_tilt", "rel_up_5d", "tilt", g) for g in [0.0, 0.5, 1.0, 2.0, 4.0]]


def sh(r):
    return float(r.mean() / r.std() * np.sqrt(252))


def main():
    c = sqlite3.connect(DB)
    w = sim.W(c)
    k = sum(1 for x in w.u[w.i0:w.i1 + 1] if x < SPLIT) - 1
    o = []
    for tp, t, p, x in C:
        v = np.array(sim.run(w, tp, {p: x}, 5, 1, w.i0, w.i1, t)[0])
        r = np.diff(v) / v[:-1]
        o.append((tp, t, p, x, sh(r[:k]), sh(r[k:]), sh(r)))
    d = pd.DataFrame(o, columns=["strategy", "task", "setting", "value", "sharpe_dev", "sharpe_test", "sharpe_all"])
    d["picked"] = 0
    for _, g in d.groupby(["strategy", "task"]):
        d.loc[g.sharpe_dev.idxmax(), "picked"] = 1
    d.to_csv(os.path.join(R, "results", "tuning.csv"), index=False)
    print(d.round(3).to_string(index=False))
    c.close()


if __name__ == "__main__":
    main()
