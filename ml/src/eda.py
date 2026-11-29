# Names that must stay: DB, the function name main, the output file names in figures/, and every table and column name. Names that can change: R, c, d, p, f, a, k, x, i, the colors and sizes.
import sqlite3, os, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as md
from matplotlib.ticker import FixedLocator, FuncFormatter
from matplotlib.colors import LinearSegmentedColormap

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
FG = os.path.join(R, "figures")
T1, T2, G = "#191919", "#666666", "#e5e5e5"
S = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
plt.rcParams.update({"font.size": 9, "axes.edgecolor": G, "axes.labelcolor": T2, "xtick.color": T2, "ytick.color": T2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": G, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": "white"})


def sv(f, n):
    f.savefig(os.path.join(FG, n), dpi=300, bbox_inches="tight")
    plt.close(f)


def ti(a, s):
    a.set_title(s, loc="left", color=T1, fontsize=10)


def main():
    os.makedirs(FG, exist_ok=True)
    c = sqlite3.connect(DB)
    p = pd.read_sql("SELECT a.symbol, a.asset_type, p.price_date, p.close FROM daily_prices p JOIN assets a USING (asset_id)", c)
    p["price_date"] = pd.to_datetime(p.price_date)
    w = p.pivot(index="price_date", columns="symbol", values="close")

    f, a = plt.subplots(figsize=(7.0, 2.7))
    k = ["SPY", "AAPL", "GLD", "USO", "BTC"]
    w0 = w.loc["2013-04-29":]
    for i, s in enumerate(k):
        y = w0[s] / w0[s].iloc[0] * 100
        a.plot(y.index, y, color=S[i], lw=1.5, label=s)
    for s, o in [("BTC", 0), ("AAPL", 0), ("SPY", 1), ("USO", 0)]:
        y = w0[s] / w0[s].iloc[0] * 100
        a.annotate(s, (y.index[-1], y.iloc[-1]), xytext=(5, o * -2), textcoords="offset points", color=T1, va="center", fontsize=8)
    a.set_yscale("log")
    a.set_ylabel("Indexed to 100 (log scale)")
    a.xaxis.set_major_locator(md.YearLocator())
    a.xaxis.set_major_formatter(md.DateFormatter("%Y"))
    a.set_xlim(w0.index[0], w0.index[-1] + pd.Timedelta(days=120))
    ti(a, "Bitcoin grew about 50 times while the others moved far less, so the scale is logarithmic")
    a.legend(frameon=False, loc="upper left", labelcolor=T1, ncol=5, fontsize=8)
    sv(f, "price_index.png")

    r = w.pct_change(fill_method=None)
    o = p.drop_duplicates("symbol").sort_values(["asset_type", "symbol"]).symbol.tolist()
    m = r[o].corr()
    m.round(3).to_csv(os.path.join(R, "results", "return_correlations.csv"))
    d = pd.read_csv(os.path.join(R, "results", "clusters.csv"))
    f, (a, b) = plt.subplots(1, 2, figsize=(7.0, 3.3), gridspec_kw={"width_ratios": [1, 1.05]})
    h = a.imshow(m.values, cmap=LinearSegmentedColormap.from_list("b", ["#cce3fd", "#338ced", "#0e3d7e"]), vmin=m.values.min(), vmax=1)
    a.set_xticks(range(len(o)), o, rotation=90, fontsize=6)
    a.set_yticks(range(len(o)), o, fontsize=6)
    a.grid(False)
    for s in a.spines.values():
        s.set_visible(False)
    z = f.colorbar(h, ax=a, fraction=0.046, pad=0.03)
    z.ax.tick_params(labelsize=6)
    ti(a, "Return correlation")
    for i, (g, q) in enumerate(d.groupby("cluster_id")):
        b.scatter(q.ann_vol, -q.max_dd, s=34, color=S[i], edgecolor="white", linewidth=1.0, label=f"Cluster {g}", zorder=3)
    for _, x in d[d.symbol.isin(["VOO", "WMT", "GLD", "TSLA", "AMZN", "JPM", "SLV", "USO", "NVDA", "BTC", "ETH"])].iterrows():
        b.annotate(x.symbol, (x.ann_vol, -x.max_dd), xytext=(4, 3), textcoords="offset points", fontsize=6.5, color=T1)
    b.annotate("SPY, VTI, DIA, QQQ, IWM, MSFT, AAPL, GOOGL, V, META", (0.2, 0.6), xytext=(0.42, 0.27), fontsize=6.5, color=T2, arrowprops={"arrowstyle": "-", "color": T2, "lw": 0.6})
    b.set_xlabel("Annualized volatility")
    b.set_ylabel("Max drawdown (drop from peak)")
    b.legend(frameon=False, loc="center right", labelcolor=T1, fontsize=7)
    ti(b, "K Means risk groups")
    f.tight_layout()
    sv(f, "data_overview.png")

    d = pd.read_sql("SELECT task, model_name, fold, roc_auc FROM model_runs WHERE feature_set = 'all' AND model_name IN ('logreg', 'rf', 'gb')", c)
    f, ax = plt.subplots(1, 2, figsize=(7.0, 2.6), sharey=True)
    for a, t, ttl in zip(ax, ["up_5d", "rel_up_5d"], ["Up over 5 days", "Above the median over 5 days"]):
        a.axhline(0.5, color=T2, lw=1.1, ls="--")
        for i, n in enumerate(["logreg", "rf", "gb"]):
            q = d[(d.task == t) & (d.model_name == n)].sort_values("fold")
            a.plot(q.fold, q.roc_auc, color=S[i], lw=1.5, marker="o", ms=4, mec="white", mew=1.0, label=n)
        a.set_xticks(range(2010, 2018, 1), [str(x)[2:] for x in range(2010, 2018)])
        a.set_xlabel("Test year (20xx)")
        ti(a, ttl)
    ax[0].set_ylabel("ROC AUC (0.5 is a coin flip)")
    ax[0].legend(frameon=False, loc="upper left", labelcolor=T1, ncol=3, fontsize=7)
    f.tight_layout()
    sv(f, "auc_by_fold.png")

    q = pd.read_csv(os.path.join(R, "results", "rf_importance.csv"))
    f, ax = plt.subplots(1, 2, figsize=(7.0, 2.7))
    for a, t, ttl in zip(ax, ["up_5d", "rel_up_5d"], ["Up over 5 days", "Above the median over 5 days"]):
        x = q[q.task == t].groupby("feature").importance.mean().sort_values()
        a.barh(x.index, x.values, color=S[0], height=0.62)
        a.tick_params(axis="y", labelsize=7)
        a.grid(axis="y", visible=False)
        a.set_xlabel("Average importance")
        ti(a, ttl)
    f.tight_layout()
    sv(f, "rf_importance.png")

    p = p.sort_values(["symbol", "price_date"])
    p["r"] = p.groupby("symbol").close.pct_change() * 100
    k = ["stock", "etf", "commodity", "crypto"]
    u = pd.read_sql("SELECT a.asset_type, f.up_5d FROM features f JOIN assets a USING (asset_id) WHERE f.up_5d IS NOT NULL", c)
    m = u.groupby("asset_type").up_5d.mean() * 100
    f, ax = plt.subplots(1, 3, figsize=(7.0, 2.5), gridspec_kw={"width_ratios": [1.3, 1, 1]})
    w0 = w.loc["2013-04-29":]
    for i, z in enumerate(["SPY", "AAPL", "GLD", "USO", "BTC"]):
        y = w0[z] / w0[z].iloc[0] * 100
        ax[0].plot(y.index, y, color=S[i], lw=1.3)
    ax[0].set_yscale("log")
    ax[0].set_ylabel("Indexed to 100 (log scale)")
    ax[0].xaxis.set_major_locator(md.YearLocator(2))
    ax[0].xaxis.set_major_formatter(md.DateFormatter("%Y"))
    for z in ["SPY", "AAPL", "GLD", "USO", "BTC"]:
        y = w0[z] / w0[z].iloc[0] * 100
        ax[0].annotate(z, (y.index[-1], y.iloc[-1]), xytext=(3, 0), textcoords="offset points", color=T1, va="center", fontsize=7)
    ax[0].set_xlim(w0.index[0], w0.index[-1] + pd.Timedelta(days=330))
    ti(ax[0], "Prices indexed to 100")
    ax[1].boxplot([p.r[p.asset_type == z].dropna() for z in k], whis=(1, 99), showfliers=False, widths=0.55, patch_artist=True,
                  medianprops={"color": T1}, boxprops={"facecolor": "#e8f0fb", "edgecolor": S[0]}, whiskerprops={"color": S[0]}, capprops={"color": S[0]})
    ax[1].set_xticks(range(1, 5))
    ax[1].set_xticklabels(k, rotation=30, ha="right", fontsize=8)
    ax[1].set_ylabel("Daily return (%)")
    ti(ax[1], "Daily returns (1st to 99th pct)")
    ax[2].bar(k, [m[z] for z in k], color=S[1], width=0.55)
    ax[2].set_xticks(range(4))
    ax[2].set_xticklabels(k, rotation=30, ha="right", fontsize=8)
    for i, z in enumerate(k):
        ax[2].text(i, m[z] + 1.5, f"{m[z]:.1f}%", ha="center", fontsize=7, color=T1)
    ax[2].axhline(u.up_5d.mean() * 100, color=T2, ls="--", lw=1)
    ax[2].text(-0.4, 68, f"dashed line: all assets, {u.up_5d.mean() * 100:.1f}%", ha="left", fontsize=7, color=T2)
    ax[2].set_ylim(0, 75)
    ax[2].set_ylabel("Share of days (%)")
    ti(ax[2], "Gain 5 days later")
    f.tight_layout()
    sv(f, "eda_returns.png")

    v = pd.read_sql("SELECT a.name, s.snap_date, s.total_value FROM performance_snapshots s JOIN agents a USING (agent_id) WHERE a.name IN ('short_term', 'mid_term', 'long_term', 'ml_signal', 'ml_relative', 'ml_wide', 'equal_weight', 'buy_hold_spy')", c)
    v["snap_date"] = pd.to_datetime(v.snap_date)
    v = v.pivot(index="snap_date", columns="name", values="total_value")
    f, a = plt.subplots(figsize=(7.0, 3.3))
    for i, n in enumerate(["short_term", "mid_term", "long_term", "ml_signal", "ml_relative", "ml_wide", "equal_weight", "buy_hold_spy"]):
        a.plot(v.index, v[n], color=S[i], lw=1.5, label=n)
    for n, o in [("ml_relative", 4), ("equal_weight", 5), ("ml_wide", -6), ("short_term", 6), ("buy_hold_spy", 0)]:
        a.annotate(n, (v.index[-1], v[n].iloc[-1]), xytext=(5, o), textcoords="offset points", color=T1, va="center", fontsize=7)
    a.set_yscale("log")
    a.yaxis.set_major_locator(FixedLocator([10000, 20000, 50000, 100000]))
    a.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x / 1000:.0f}k"))
    a.yaxis.set_minor_formatter(FuncFormatter(lambda x, _: ""))
    a.set_ylabel("Portfolio value (log scale)")
    a.set_xlim(v.index[0], v.index[-1] + pd.Timedelta(days=330))
    a.legend(frameon=False, loc="upper left", labelcolor=T1, ncol=4, fontsize=7)
    ti(a, "Each agent started with $10,000 on Jan 4, 2010")
    sv(f, "equity_curves.png")
    c.close()


if __name__ == "__main__":
    main()
