# Names that must stay: DB, the function name main and every table and column name. Names that can change: R, c, d, s, k, x, the loop variables.
import sqlite3, os, pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")


def main():
    c = sqlite3.connect(DB)
    c.executescript(open(os.path.join(R, "sql", "views.sql")).read())
    d = pd.read_sql("SELECT a.asset_id, a.symbol, v.ann_vol, v.max_drawdown AS max_dd FROM v_asset_summary v JOIN assets a USING (symbol)", c)
    x = StandardScaler().fit_transform(d[["ann_vol", "max_dd"]])
    d["cluster_id"] = KMeans(n_clusters=3, n_init=10, random_state=0).fit_predict(x)
    c.execute("DELETE FROM asset_clusters")
    c.executemany("INSERT INTO asset_clusters VALUES (?,?,?,?)", d[["asset_id", "ann_vol", "max_dd", "cluster_id"]].itertuples(index=False, name=None))
    c.commit()
    print(d.sort_values(["cluster_id", "ann_vol"]).to_string(index=False))
    d.to_csv(os.path.join(R, "results", "clusters.csv"), index=False)
    c.close()


if __name__ == "__main__":
    main()
