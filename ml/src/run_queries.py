# Names that must stay: DB, the function name main and the file names queries.sql and query_outputs.txt. Names that can change: R, c, o, q, i, d.
import sqlite3, os, pandas as pd

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")


def main():
    c = sqlite3.connect(DB)
    c.executescript(open(os.path.join(R, "sql", "views.sql")).read())
    q = [s.strip() for s in open(os.path.join(R, "sql", "queries.sql")).read().split(";") if "SELECT" in s]
    o = []
    for i, s in enumerate(q, 1):
        d = pd.read_sql(s, c)
        o.append(f"Q{i}\n{d.to_string(index=False)}\n")
    open(os.path.join(R, "results", "query_outputs.txt"), "w").write("\n".join(o))
    print("\n".join(o))
    c.close()


if __name__ == "__main__":
    main()
