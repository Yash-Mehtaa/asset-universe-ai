# Names that must stay: A, DB, RAW, START, END, the function name main, and every table and column name. Names that can change: f, d, c, r, n, k, g, the loop variables.
import sqlite3, pandas as pd, os

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
RAW = os.path.join(R, "data", "raw")
START = "2005-02-25"
END = "2017-11-06"
A = [
    ("AAPL", "aapl.us.txt", "stock", "Apple"), ("MSFT", "msft.us.txt", "stock", "Microsoft"),
    ("GOOGL", "googl.us.txt", "stock", "Alphabet"), ("AMZN", "amzn.us.txt", "stock", "Amazon"),
    ("NVDA", "nvda.us.txt", "stock", "NVIDIA"), ("META", "fb.us.txt", "stock", "Meta (Facebook)"),
    ("TSLA", "tsla.us.txt", "stock", "Tesla"), ("JPM", "jpm.us.txt", "stock", "JPMorgan Chase"),
    ("V", "v.us.txt", "stock", "Visa"), ("WMT", "wmt.us.txt", "stock", "Walmart"),
    ("SPY", "spy.us.txt", "etf", "SPDR S&P 500"), ("QQQ", "qqq.us.txt", "etf", "Invesco QQQ"),
    ("VOO", "voo.us.txt", "etf", "Vanguard S&P 500"), ("VTI", "vti.us.txt", "etf", "Vanguard Total Market"),
    ("IWM", "iwm.us.txt", "etf", "iShares Russell 2000"), ("DIA", "dia.us.txt", "etf", "SPDR Dow Jones"),
    ("GLD", "gld.us.txt", "commodity", "SPDR Gold"), ("SLV", "slv.us.txt", "commodity", "iShares Silver"),
    ("USO", "uso.us.txt", "commodity", "US Oil Fund"),
    ("BTC", "btc.crypto.csv", "crypto", "Bitcoin"), ("ETH", "eth.crypto.csv", "crypto", "Ethereum"),
]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    c = sqlite3.connect(DB)
    c.executescript(open(os.path.join(R, "sql", "schema.sql")).read())
    g = pd.read_csv(os.path.join(RAW, "spy.us.txt"), parse_dates=["Date"])
    cal = set(g.loc[(g.Date >= START) & (g.Date <= END), "Date"])
    n = 0
    for s, f, t, nm in A:
        c.execute("INSERT INTO assets (symbol, src_symbol, asset_type, name) VALUES (?,?,?,?)", (s, f.split(".")[0].upper(), t, nm))
        i = c.execute("SELECT asset_id FROM assets WHERE symbol=?", (s,)).fetchone()[0]
        d = pd.read_csv(os.path.join(RAW, f), parse_dates=["Date"])
        d = d[["Date", "Open", "High", "Low", "Close", "Volume"]]
        d.columns = ["price_date", "open", "high", "low", "close", "volume"]
        d = d[(d.price_date >= START) & (d.price_date <= END)].copy()
        L = []

        def lg(k, v, a, x=None):
            L.append((i, k, int(v), a, x))

        v = int(d.isna().any(axis=1).sum())
        d = d.dropna()
        lg("null_values", v, "dropped" if v else "none")
        v = int(d.price_date.duplicated().sum())
        d = d.drop_duplicates("price_date", keep="last")
        lg("duplicate_dates", v, "dropped" if v else "none")
        m = (d[["open", "high", "low", "close"]] <= 0).any(axis=1)
        d = d[~m]
        lg("nonpositive_price", m.sum(), "dropped" if m.sum() else "none")
        m = d.high < d.low
        d = d[~m]
        lg("high_below_low", m.sum(), "dropped" if m.sum() else "none")
        m = (d.open > d.high) | (d.open < d.low) | (d.close > d.high) | (d.close < d.low)
        d.loc[m, "high"] = d.loc[m, ["open", "high", "close"]].max(axis=1)
        d.loc[m, "low"] = d.loc[m, ["open", "low", "close"]].min(axis=1)
        lg("open_close_outside_range", m.sum(), "fixed" if m.sum() else "none", "high and low stretched to include open and close")
        m = ~d.price_date.isin(cal)
        w = ", ".join(x.strftime("%Y-%m-%d") for x in d.loc[m, "price_date"]) if 0 < m.sum() <= 3 else "weekends and holidays not in the SPY calendar"
        d = d[~m]
        lg("off_calendar_rows", m.sum(), "dropped" if m.sum() else "none", w)
        d = d.sort_values("price_date")
        mi = {x for x in cal if d.price_date.min() <= x <= d.price_date.max()} - set(d.price_date)
        lg("missing_vs_calendar", len(mi), "kept" if mi else "none", "calendar days inside the asset's date range with no row")
        v = int((d.volume == 0).sum())
        lg("zero_volume_days", v, "kept" if v else "none")
        r = d.close.pct_change().abs()
        v = int((r > 0.20).sum())
        lg("moves_over_20pct", v, "kept" if v else "none", ", ".join(x.strftime("%Y-%m-%d") for x in d.loc[r > 0.20, "price_date"]) or None)
        c.executemany("INSERT INTO data_quality_log (asset_id, check_name, n_rows, action, detail) VALUES (?,?,?,?,?)", L)
        d["price_date"] = d.price_date.dt.strftime("%Y-%m-%d")
        d.insert(0, "asset_id", i)
        d["volume"] = d.volume.astype("int64")
        c.executemany("INSERT INTO daily_prices VALUES (?,?,?,?,?,?,?)", d.itertuples(index=False, name=None))
        n += len(d)
    c.commit()
    print("assets", len(A), "price rows", n)
    c.close()


if __name__ == "__main__":
    main()
