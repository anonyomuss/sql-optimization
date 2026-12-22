"""Addım 7: icra müddətlərinin təhlili və qrafiklər."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from db import RESULTS

BLUE, ORANGE = "#257de0", "#f47230"  # indeksli / indekssiz
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.axisbelow": True, "savefig.dpi": 160,
})


def summarize(timings):
    g = timings.groupby(["query", "title", "phase"])["ms"]
    table = g.agg(median=np.median, mean=np.mean, std=lambda x: np.std(x, ddof=1),
                  p95=lambda x: np.percentile(x, 95)).unstack("phase")
    out = pd.DataFrame({f"{stat}_{phase}": table[stat][phase]
                        for stat in ["median", "mean", "std", "p95"] for phase in ["before", "after"]})
    out["speedup"] = out["median_before"] / out["median_after"]
    out["saved_pct"] = (1 - out["median_after"] / out["median_before"]) * 100
    return out.round(3).reset_index()


def save(fig, name):
    fig.savefig(RESULTS / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fmt(ms):
    return f"{ms:.2f}" if ms < 10 else f"{ms:.0f}"


def plot_queries(s):
    """Müddətlər 1000 dəfəyə qədər fərqləndiyi üçün loqarifmik oxda nöqtələr."""
    fig, ax = plt.subplots(figsize=(9, 4.6))
    y = np.arange(len(s))[::-1]
    ax.hlines(y, s["median_after"], s["median_before"], color="#cfcfcf", lw=2, zorder=1)
    ax.scatter(s["median_before"], y, s=130, color=ORANGE, label="İndekssiz", zorder=3)
    ax.scatter(s["median_after"], y, s=60, color=BLUE, label="İndeksli", zorder=3)
    for yi, r in zip(y, s.itertuples()):
        left, right = sorted([r.median_before, r.median_after])
        ax.annotate(fmt(left), (left, yi), (-9, 0), textcoords="offset points", ha="right", va="center")
        ax.annotate(fmt(right), (right, yi), (9, 0), textcoords="offset points", ha="left", va="center")
        ratio = f"{r.speedup:.0f}×" if r.speedup >= 10 else f"{r.speedup:.1f}×"
        ax.text(1.0, yi, ratio, transform=ax.get_yaxis_transform(), ha="right", va="center", weight="bold")
    ax.text(1.0, len(s) - 0.45, "sürətlənmə", transform=ax.get_yaxis_transform(), ha="right", color=MUTED)
    ax.set_xscale("log")
    ax.set_xlim(s["median_after"].min() / 3, s["median_before"].max() * 8)
    ax.set_ylim(-0.6, len(s) - 0.2)
    ax.set_yticks(y, [f"{q}  {t}" for q, t in zip(s["query"], s["title"])])
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Median icra müddəti, ms (loqarifmik miqyas)")
    ax.set_title("İndeksdən əvvəl və sonra sorğuların icra müddəti", pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, borderaxespad=0.2)
    save(fig, "01_query_times.png")


def plot_runs(timings):
    """Hər icranın müddəti: ölçmələrin nə qədər sabit olduğunu göstərir."""
    names = sorted(timings["query"].unique())
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.4), sharex=True)
    for ax, q in zip(axes.flat, names):
        for phase, color, label in [("before", ORANGE, "İndekssiz"), ("after", BLUE, "İndeksli")]:
            d = timings[(timings["query"] == q) & (timings["phase"] == phase)]
            ax.plot(d["run"], d["ms"], color=color, lw=1.8, label=label)
        ax.set_title(f"{q}  {d['title'].iloc[0]}", fontsize=9)
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=GRID)
        ax.tick_params(length=0, labelsize=8)
    for ax in axes[1]:
        ax.set_xlabel("İcra nömrəsi")
    for ax in axes[:, 0]:
        ax.set_ylabel("ms")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.suptitle("Ayrı-ayrı icraların müddəti", x=0.01, ha="left", weight="bold")
    fig.legend(handles, labels, loc="upper right", ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "02_run_stability.png")


def plot_cost(inserts, sizes):
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.4), gridspec_kw={"width_ratios": [1, 1.3]})
    med = inserts.groupby("phase")["ms"].median()
    bars = a.bar(["İndekssiz", "İndeksli"], [med["before"], med["after"]], color=[ORANGE, BLUE], width=0.45)
    a.bar_label(bars, fmt="%.0f ms", padding=3)
    a.set_ylim(0, med.max() * 1.12)
    a.set_title("10 000 sətrin INSERT müddəti", pad=10)
    a.set_yticks([])
    a.spines["left"].set_visible(False)
    a.tick_params(length=0, colors=INK)
    sizes = sizes.sort_values("mb")
    bars = b.barh(sizes["index"], sizes["mb"], color=BLUE, height=0.5)
    b.bar_label(bars, fmt="%.1f MB", padding=3)
    b.set_title("İndekslərin diskdə tutduğu yer")
    b.set_xticks([])
    b.spines["bottom"].set_visible(False)
    b.tick_params(length=0)
    fig.tight_layout(w_pad=3)
    save(fig, "03_index_cost.png")


def plot_data():
    month = pd.read_csv(RESULTS / "by_month.csv", parse_dates=["month"])
    hist = pd.read_csv(RESULTS / "amount_histogram.csv")
    stats = pd.read_csv(RESULTS / "statistics.csv", index_col=0)["məbləğ (AZN)"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.6))
    a.bar(hist["from"], hist["count"] / 1000, width=46, align="edge", color=BLUE)
    top = hist["count"].max() / 1000
    for key, height in [("median", 1.0), ("orta", 0.8)]:
        a.axvline(stats[key], color=INK, lw=1.2, ls="--")
        a.text(stats[key] + 12, top * height, f"{key}: {stats[key]:.0f} AZN", va="top",
               bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
    a.set_title("Sifariş məbləğinin paylanması")
    a.set_xlabel("Məbləğ, AZN (1000-dən böyüklər göstərilmir)")
    a.set_ylabel("Sifariş sayı, min")
    b.plot(month["month"], month["total_amount"] / 1e6, color=BLUE, lw=2)
    b.set_ylim(bottom=0)
    b.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
    b.xaxis.set_major_formatter(mdates.DateFormatter("%m.%Y"))
    b.set_title("Aylıq dövriyyə")
    b.set_ylabel("milyon AZN")
    for ax in (a, b):
        ax.grid(axis="y", color=GRID)
        ax.tick_params(length=0)
    fig.tight_layout(w_pad=3)
    save(fig, "04_data_overview.png")


def main():
    timings = pd.read_csv(RESULTS / "timings.csv")
    summary = summarize(timings)
    summary.to_csv(RESULTS / "summary.csv", index=False)
    print(summary[["query", "median_before", "median_after", "std_before", "std_after",
                   "speedup", "saved_pct"]].to_string(index=False))
    plot_queries(summary)
    plot_runs(timings)
    plot_cost(pd.read_csv(RESULTS / "insert_timings.csv"), pd.read_csv(RESULTS / "index_sizes.csv"))
    plot_data()


if __name__ == "__main__":
    main()
