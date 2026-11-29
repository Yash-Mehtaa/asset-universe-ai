# Names that must stay: DB, F7, FA, T, Y, the function name main, and every table and column name. Names that can change: R, c, d, e, g, k, m, p, q, u, x, the loop variables.
import sqlite3, os, json, time, warnings
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
F7 = ["ret_1d", "ret_5d", "ret_20d", "ma_ratio", "vol_20", "rsi_14", "vol_chg"]
FA = F7 + ["ret_60d", "mkt_ret_5d", "rel_ret_20", "rank_ret_20", "dist_hi_60", "type_etf", "type_commodity", "type_crypto"]
T = ["up_5d", "rel_up_5d"]
Y = list(range(2010, 2018))
M = {
    "logreg": (lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)), {"logisticregression__C": [0.01, 1.0]}),
    "rf": (lambda: RandomForestClassifier(n_estimators=150, max_depth=6, random_state=0, n_jobs=2), {"min_samples_leaf": [50, 300]}),
    "gb": (lambda: HistGradientBoostingClassifier(learning_rate=0.05, max_depth=3, early_stopping=False, random_state=0), {"max_iter": [60, 150]}),
}


def ic(d, p):
    q = d.assign(p=p).groupby("price_date").filter(lambda g: len(g) >= 5)
    s = q.groupby("price_date").apply(lambda g: spearmanr(g.p, g.fwd_ret_5d)[0], include_groups=False)
    return float(s.mean())


def main():
    c = sqlite3.connect(DB)
    c.execute("PRAGMA foreign_keys = ON")
    c.executescript("DELETE FROM predictions; DELETE FROM model_runs;")
    d = pd.read_sql("SELECT f.*, a.asset_type FROM features f JOIN assets a USING (asset_id) WHERE f.up_5d IS NOT NULL ORDER BY f.price_date, f.asset_id", c)
    for k in ["etf", "commodity", "crypto"]:
        d["type_" + k] = (d.asset_type == k).astype(int)
    u = sorted(d.price_date.unique())
    imp = []
    for y in Y:
        t0 = min(x for x in u if x.startswith(str(y)))
        cut = u[u.index(t0) - 5]
        tr = d[d.price_date < cut]
        te = d[d.price_date.str.startswith(str(y))]
        for t in T:
            best = {}
            for fs, cols in [("base7", F7), ("all", FA)]:
                t1 = time.time()
                e = [("always_up", DummyClassifier(strategy="constant", constant=1).fit(tr[cols], tr[t]), None, None)]
                for k, (mk, g) in M.items():
                    s = GridSearchCV(mk(), g, cv=TimeSeriesSplit(3, gap=110), scoring="roc_auc", n_jobs=1).fit(tr[cols], tr[t])
                    e.append((k, s.best_estimator_, s.best_params_, s.best_score_))
                for k, m, pa, cv in e:
                    p = m.predict_proba(te[cols])[:, 1]
                    h = (p > 0.5).astype(int)
                    yt = te[t]
                    r = (accuracy_score(yt, h), precision_score(yt, h, zero_division=0), recall_score(yt, h, zero_division=0), f1_score(yt, h, zero_division=0),
                         roc_auc_score(yt, p), ic(te, p) if k != "always_up" else None)
                    best[(fs, k)] = (m, pa, cv, p, h, r)
                    if k == "rf" and fs == "all":
                        imp += [(t, y, a, float(b)) for a, b in zip(cols, m.feature_importances_)]
                print(y, t, fs, round(time.time() - t1), "s", flush=True)
            sel = max(["logreg", "rf", "gb"], key=lambda k: best[("all", k)][2])
            for (fs, k), (m, pa, cv, p, h, r) in list(best.items()) + [(("all", "ml_signal"), best[("all", sel)])]:
                pj = json.dumps({"model": sel, **(pa or {})}) if k == "ml_signal" else json.dumps(pa)
                if fs == "base7" and k == "ml_signal":
                    continue
                cur = c.execute("INSERT INTO model_runs (task, model_name, feature_set, fold, train_start, train_end, test_start, test_end, n_train, n_test, params, cv_auc, accuracy, prec, rec, f1, roc_auc, ic) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (t, k, fs, y, tr.price_date.min(), tr.price_date.max(), te.price_date.min(), te.price_date.max(), len(tr), len(te), pj, cv) + tuple(r))
                if fs == "all" and k != "always_up":
                    c.executemany("INSERT INTO predictions VALUES (?,?,?,?,?,?)",
                                  [(cur.lastrowid, int(a), b, float(q), int(z), int(w)) for a, b, q, z, w in zip(te.asset_id, te.price_date, p, h, te[t])])
            c.commit()
    pd.DataFrame(imp, columns=["task", "fold", "feature", "importance"]).to_csv(os.path.join(R, "results", "rf_importance.csv"), index=False)
    c.close()


if __name__ == "__main__":
    main()
