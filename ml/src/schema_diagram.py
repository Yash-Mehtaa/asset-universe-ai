# Names that must stay: DB, FG, the output file name er_diagram.png, and every table name. Names that can change: the layout, colors, and sizes.
import sqlite3, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(R, "asset_universe.db")
FG = os.path.join(R, "figures")
T1, T2 = "#191919", "#555555"
S = ["#257de0", "#f47230", "#00b894"]
G = [("Price data", 0, ["assets", "daily_prices", "features", "data_quality_log"]),
     ("ML results", 1, ["model_runs", "predictions", "asset_clusters"]),
     ("Simulator", 2, ["agents", "strategies", "decisions", "strategy_history"]),
     ("Simulator", 2, ["trades", "holdings", "performance_snapshots", "backtest_results"])]


def mix(h, k):
    r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
    return "#%02x%02x%02x" % tuple(int(v + (255 - v) * k) for v in (r, g, b))


def main():
    os.makedirs(FG, exist_ok=True)
    c = sqlite3.connect(DB)
    W, H, bw, bh, gx = 7.0, 3.35, 1.64, 0.7, 0.1
    f, a = plt.subplots(figsize=(W, H))
    a.set_xlim(0, W)
    a.set_ylim(0, H)
    a.axis("off")
    for j, (g, ci, ts) in enumerate(G):
        x = j * (bw + gx) + 0.05
        if j != 3:
            a.text(x, H - 0.1, g, fontsize=7.5, color=T2, va="center", fontweight="bold")
        for i, t in enumerate(ts):
            y = H - 0.25 - (i + 1) * (bh + 0.07) + 0.07
            n = c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            pk = [r[1] for r in c.execute(f"PRAGMA table_info({t})").fetchall() if r[5]]
            fk = []
            for r in c.execute(f"PRAGMA foreign_key_list({t})").fetchall():
                if r[2] not in fk:
                    fk.append(r[2])
            a.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle="round,pad=0,rounding_size=0.05", fc=mix(S[ci], 0.88), ec=S[ci], lw=1.0))
            a.text(x + 0.06, y + bh - 0.09, t, fontsize=7, fontweight="bold", color=T1, va="center")
            a.text(x + 0.06, y + bh - 0.21, f"{n:,} rows", fontsize=5.6, color=T2, va="center")
            s = "PK: " + ", ".join(pk) + ("\nFK: " + ", ".join(fk) if fk else "")
            a.text(x + 0.06, y + bh - 0.29, s, fontsize=5.5, color=T1, va="top", linespacing=1.35)
    f.savefig(os.path.join(FG, "er_diagram.png"), dpi=200, bbox_inches="tight")
    plt.close(f)


if __name__ == "__main__":
    main()
    print("ok")
