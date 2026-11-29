# Names that must stay: DB, the function name main, the index name idx_prices_date and the output file name index_benchmark.txt. Names that can change: R, c, q, t, n, k, i, s, o.
import sqlite3, os, time, statistics

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
Q = "SELECT COUNT(*), AVG(close) FROM daily_prices WHERE price_date BETWEEN '2016-03-01' AND '2016-03-31'"


def run(c, n=300):
    t = []
    for _ in range(n):
        s = time.perf_counter()
        c.execute(Q).fetchall()
        t.append(time.perf_counter() - s)
    return statistics.median(t) * 1000


def main():
    o = []
    for k in ("with index", "without index"):
        c = sqlite3.connect(":memory:")
        sqlite3.connect(DB).backup(c)
        if k == "without index":
            c.execute("DROP INDEX idx_prices_date")
        p = " | ".join(r[3] for r in c.execute("EXPLAIN QUERY PLAN " + Q))
        o.append(f"{k}: median {run(c):.4f} ms over 300 runs | plan: {p}")
    open(os.path.join(R, "results", "index_benchmark.txt"), "w").write("\n".join(o) + "\n")
    print("\n".join(o))


if __name__ == "__main__":
    main()
