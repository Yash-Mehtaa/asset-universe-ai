# Names that must stay: DB, the function name main, and the path sql/features.sql. Names that can change: R, c.
import sqlite3, os

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")


def main():
    c = sqlite3.connect(DB)
    c.executescript(open(os.path.join(R, "sql", "features.sql")).read())
    c.commit()
    print("features rows", c.execute("SELECT COUNT(*) FROM features").fetchone()[0])
    c.close()


if __name__ == "__main__":
    main()
