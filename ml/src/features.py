# Names that must stay: DB, R and the sql file name features.sql. Names that can change: c, n.
import sqlite3, os

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")


def main():
    c = sqlite3.connect(DB)
    c.executescript(open(os.path.join(R, "sql", "features.sql")).read())
    c.commit()
    n = c.execute("SELECT COUNT(*), SUM(up_5d IS NULL), AVG(up_5d) FROM features").fetchone()
    print("feature rows", n[0], "rows without label", n[1], "share up", round(n[2], 4))
    c.close()


if __name__ == "__main__":
    main()
