# Names that must stay: A, S, DB, RAW, START, the function name main, and every table and column name. Names that can change: f, d, c, r, n, k, the loop variables.
import sqlite3, pandas as pd, os, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
RAW = os.path.join(R, "data", "raw")
START = "2012-11-12"
A = [
    ("AAPL", "aapl", "stock", "Apple"), ("MSFT", "msft", "stock", "Microsoft"),
    ("GOOGL", "googl", "stock", "Alphabet"), ("AMZN", "amzn", "stock", "Amazon"),
    ("NVDA", "nvda", "stock", "NVIDIA"), ("META", "fb", "stock", "Meta (Facebook)"),
    ("TSLA", "tsla", "stock", "Tesla"), ("JPM", "jpm", "stock", "JPMorgan Chase"),
    ("V", "v", "stock", "Visa"), ("WMT", "wmt", "stock", "Walmart"),
    ("SPY", "spy", "etf", "SPDR S&P 500"), ("QQQ", "qqq", "etf", "Invesco QQQ"),
    ("VOO", "voo", "etf", "Vanguard S&P 500"), ("VTI", "vti", "etf", "Vanguard Total Market"),
    ("IWM", "iwm", "etf", "iShares Russell 2000"), ("DIA", "dia", "etf", "SPDR Dow Jones"),
    ("GLD", "gld", "commodity", "SPDR Gold"), ("SLV", "slv", "commodity", "iShares Silver"),
    ("USO", "uso", "commodity", "US Oil Fund"),
]


def path(k):
    return os.path.join(RAW, k + ".us.txt")


def main():
    if os.path.exists(DB):
        os.remove(DB)
    c = sqlite3.connect(DB)
    c.executescript(open(os.path.join(R, "sql", "schema.sql")).read())
    spy = pd.read_csv(path("spy"), parse_dates=["Date"])
    cal = set(spy.loc[spy.Date >= START, "Date"])
    n = 0
    for s, k, t, nm in A:
        c.execute("INSERT INTO assets (symbol, src_symbol, asset_type, name) VALUES (?,?,?,?)", (s, k.upper(), t, nm))
        i = c.execute("SELECT asset_id FROM assets WHERE symbol=?", (s,)).fetchone()[0]
        d = pd.read_csv(path(k), parse_dates=["Date"]).drop(columns=["OpenInt"])
        d = d[d.Date >= START].copy()
        d.columns = ["price_date", "open", "high", "low", "close", "volume"]
        r = {}
        r["null_values"] = int(d.isna().any(axis=1).sum())
        d = d.dropna()
        r["duplicate_dates"] = int(d.price_date.duplicated().sum())
        d = d.drop_duplicates("price_date", keep="last")
        r["nonpositive_price"] = int((d[["open", "high", "low", "close"]] <= 0).any(axis=1).sum())
        d = d[(d[["open", "high", "low", "close"]] > 0).all(axis=1)]
        r["high_below_low"] = int((d.high < d.low).sum())
        d = d[d.high >= d.low]
        r["open_close_outside_range"] = int(((d.open > d.high) | (d.open < d.low) | (d.close > d.high) | (d.close < d.low)).sum())
        r["zero_volume_days"] = int((d.volume == 0).sum())
        r["missing_vs_spy_calendar"] = len(cal - set(d.price_date))
        d = d.sort_values("price_date")
        m = d.close.pct_change().abs()
        r["moves_over_20pct"] = int((m > 0.20).sum())
        for q, v in r.items():
            c.execute("INSERT INTO data_quality_log (asset_id, check_name, result, detail) VALUES (?,?,?,?)",
                      (i, q, "pass" if v == 0 else "flagged", str(v)))
        for dt in d.loc[m > 0.20, "price_date"]:
            c.execute("INSERT INTO data_quality_log (asset_id, price_date, check_name, result, detail) VALUES (?,?,?,?,?)",
                      (i, dt.strftime("%Y-%m-%d"), "moves_over_20pct", "kept", "large one day move kept, not an error"))
        d["price_date"] = d.price_date.dt.strftime("%Y-%m-%d")
        d.insert(0, "asset_id", i)
        d["volume"] = d.volume.astype(int)
        c.executemany("INSERT INTO daily_prices VALUES (?,?,?,?,?,?,?)", d.itertuples(index=False, name=None))
        n += len(d)
    c.commit()
    print("assets", len(A), "price rows", n)
    c.close()


if __name__ == "__main__":
    main()
