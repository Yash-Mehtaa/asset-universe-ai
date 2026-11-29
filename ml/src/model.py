# Names that must stay: DB, F, Y, M, the function name main, and every table and column name. Names that can change: R, c, d, t, k, m, p, q, x, y, the loop variables.
import sqlite3, os, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
F = ["ret_1d", "ret_5d", "ret_20d", "ma_ratio", "vol_20", "rsi_14", "vol_chg"]
Y = [2014, 2015, 2016, 2017]
M = {
    "always_up": lambda: DummyClassifier(strategy="prior"),
    "logistic_regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "random_forest": lambda: RandomForestClassifier(n_estimators=300, max_depth=6, min_samples_leaf=50, random_state=0, n_jobs=-1),
    "gradient_boosting": lambda: GradientBoostingClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8, random_state=0),
}


def main():
    c = sqlite3.connect(DB)
    c.execute("PRAGMA foreign_keys = ON")
    c.execute("DELETE FROM predictions")
    c.execute("DELETE FROM model_runs")
    d = pd.read_sql("SELECT * FROM features WHERE up_5d IS NOT NULL ORDER BY price_date, asset_id", c)
    t = sorted(d.price_date.unique())
    imp = []
    for y in Y:
        i = next(k for k, v in enumerate(t) if v >= f"{y}-01-01")
        tr = d[d.price_date < t[i - 5]]
        te = d[(d.price_date >= t[i]) & (d.price_date < f"{y + 1}-01-01")]
        for n, mk in M.items():
            m = mk().fit(tr[F], tr.up_5d)
            p = m.predict_proba(te[F])[:, 1]
            q = (p >= 0.5).astype(int) if n != "always_up" else np.ones(len(te), dtype=int)
            if n == "always_up":
                p = np.full(len(te), tr.up_5d.mean())
            x = te.up_5d.values
            k = c.execute(
                "INSERT INTO model_runs (model_name, fold, train_start, train_end, test_start, test_end, n_train, n_test, accuracy, prec, rec, f1, roc_auc) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (n, str(y), tr.price_date.min(), tr.price_date.max(), te.price_date.min(), te.price_date.max(), len(tr), len(te),
                 accuracy_score(x, q), precision_score(x, q, zero_division=0), recall_score(x, q, zero_division=0),
                 f1_score(x, q, zero_division=0), roc_auc_score(x, p))).lastrowid
            c.executemany("INSERT INTO predictions VALUES (?,?,?,?,?,?)",
                          [(k, int(a), s, float(b), int(e), int(g)) for a, s, b, e, g in zip(te.asset_id, te.price_date, p, q, x)])
            if n == "random_forest":
                imp.append(pd.Series(m.feature_importances_, index=F, name=y))
    c.commit()
    pd.concat(imp, axis=1).to_csv(os.path.join(R, "results", "rf_feature_importance.csv"))
    print(pd.read_sql("SELECT model_name, fold, n_train, n_test, ROUND(accuracy,4) acc, ROUND(prec,4) prec, ROUND(rec,4) rec, ROUND(f1,4) f1, ROUND(roc_auc,4) auc FROM model_runs ORDER BY fold, model_name", c).to_string(index=False))
    c.close()


if __name__ == "__main__":
    main()
