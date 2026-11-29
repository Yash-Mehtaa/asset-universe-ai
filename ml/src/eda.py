# Names that must stay: DB, the function name main, the output file names in figures/, and every table and column name. Names that can change: R, c, d, p, f, a, k, x, i, the colors and sizes.
import sqlite3, os, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
FG = os.path.join(R, "figures")
T1, T2, G = "#191919", "#666666", "#e5e5e5"
S = ["#257de0", "#f47230", "#00b894", "#f2a600"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": G, "axes.labelcolor": T2, "xtick.color": T2, "ytick.color": T2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": G, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": "white"})


def sv(f, n):
    f.savefig(os.path.join(FG, n), dpi=160, bbox_inches="tight")
    plt.close(f)


def main():
    os.makedirs(FG, exist_ok=True)
    c = sqlite3.connect(DB)
    p = pd.read_sql("SELECT a.symbol, a.asset_type, p.price_date, p.close FROM daily_prices p JOIN assets a USING (asset_id)", c)
    p["price_date"] = pd.to_datetime(p.price_date)
    w = p.pivot(index="price_date", columns="symbol", values="close")

    f, a = plt.subplots(figsize=(8, 4.2))
    k = ["SPY", "AAPL", "GLD", "USO"]
    for i, s in enumerate(k):
        y = w[s] / w[s].iloc[0] * 100
        a.plot(y.index, y, color=S[i], lw=1.8, label=s)
        a.annotate(s, (y.index[-1], y.iloc[-1]), xytext=(6, 0), textcoords="offset points", color=T1, va="center", fontsize=9)
    a.set_ylabel("Price indexed to 100 on 2012-11-12")
    a.set_title("Four assets, five years: the equity ETF rose, gold and oil fell", loc="left", color=T1, fontsize=11)
    a.legend(frameon=False, loc="upper left", labelcolor=T1)
    a.set_xlim(w.index[0], w.index[-1] + pd.Timedelta(days=90))
    sv(f, "price_index.png")

    r = w.pct_change().dropna()
    o = p.drop_duplicates("symbol").sort_values(["asset_type", "symbol"]).symbol.tolist()
    m = r[o].corr()
    f, a = plt.subplots(figsize=(7.2, 6.2))
    h = a.imshow(m.values, cmap=LinearSegmentedColormap.from_list("b", ["#cce3fd", "#338ced", "#0e3d7e"]), vmin=m.values.min(), vmax=1)
    a.set_xticks(range(len(o)), o, rotation=90, fontsize=8)
    a.set_yticks(range(len(o)), o, fontsize=8)
    a.grid(False)
    for s in a.spines.values():
        s.set_visible(False)
    b = f.colorbar(h, ax=a, fraction=0.046, pad=0.03)
    b.set_label("Correlation of daily returns", color=T2)
    a.set_title("ETFs move together, commodities mostly do their own thing", loc="left", color=T1, fontsize=11)
    sv(f, "corr_heatmap.png")
    m.round(3).to_csv(os.path.join(R, "results", "return_correlations.csv"))

    d = pd.read_sql("SELECT model_name, fold, roc_auc FROM model_runs", c)
    f, a = plt.subplots(figsize=(8, 4.2))
    a.axhline(0.5, color=T2, lw=1.2, ls="--")
    a.text(2013.85, 0.4995, "always up baseline (0.50)", color=T2, fontsize=8, va="top", ha="left")
    for i, n in enumerate(["logistic_regression", "random_forest", "gradient_boosting"]):
        q = d[d.model_name == n].sort_values("fold")
        a.plot(q.fold.astype(int), q.roc_auc, color=S[i], lw=1.8, marker="o", ms=6, mec="white", mew=1.5, label=n)
    a.set_xticks([2014, 2015, 2016, 2017])
    a.set_xlim(2013.8, 2017.2)
    a.set_ylim(0.48, 0.54)
    a.set_xlabel("Test year")
    a.set_ylabel("ROC AUC")
    a.set_title("Every model stays within about 0.03 of a coin flip", loc="left", color=T1, fontsize=11)
    a.legend(frameon=False, loc="upper left", labelcolor=T1, ncol=3, fontsize=8)
    sv(f, "auc_by_fold.png")

    q = pd.read_csv(os.path.join(R, "results", "rf_feature_importance.csv"), index_col=0).mean(axis=1).sort_values()
    f, a = plt.subplots(figsize=(6.4, 3.4))
    a.barh(q.index, q.values, color=S[0], height=0.6)
    a.set_xlabel("Average importance across the four test years")
    a.set_title("Random forest feature importance", loc="left", color=T1, fontsize=11)
    a.grid(axis="y", visible=False)
    sv(f, "rf_importance.png")

    d = pd.read_csv(os.path.join(R, "results", "clusters.csv"))
    f, a = plt.subplots(figsize=(7.2, 4.6))
    for i, (g, q) in enumerate(d.groupby("cluster_id")):
        a.scatter(q.ann_vol, q.max_dd, s=70, color=S[i], edgecolor="white", linewidth=1.5, label=f"Cluster {g}", zorder=3)
    z = {"VOO": None, "SPY": ("SPY, VOO", (6, 7)), "DIA": ("DIA", (-22, -3)), "VTI": ("VTI", (6, -11)), "GOOGL": ("GOOGL", (8, -12)), "MSFT": ("MSFT", (6, 5))}
    for _, x in d.iterrows():
        t = z.get(x.symbol, (x.symbol, (5, 4)))
        if t:
            a.annotate(t[0], (x.ann_vol, x.max_dd), xytext=t[1], textcoords="offset points", fontsize=8, color=T1)
    a.set_xlabel("Annualized volatility")
    a.set_ylabel("Max drawdown")
    a.set_title("K Means groups the 19 assets by risk", loc="left", color=T1, fontsize=11)
    a.legend(frameon=False, loc="lower left", labelcolor=T1)
    sv(f, "clusters.png")
    c.close()


if __name__ == "__main__":
    main()
