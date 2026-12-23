"""Rebuild the market-making simulation. Run from the repository root: python run.py"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

teal, red, ink, gray = "#007C72", "#C65132", "#112F44", "#5D7384"
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,
    "axes.spines.left":False,"axes.edgecolor":"#c7d4da","axes.labelcolor":gray,
    "xtick.color":gray,"ytick.color":gray,"text.color":ink,"axes.titlecolor":ink,
    "legend.frameon":False,"axes.grid":True,"axes.axisbelow":True,"grid.color":"#e5eced"})


def figure(title, ylabel):
    fig, ax = plt.subplots(figsize=(8.4,4.2),layout="constrained")
    ax.set_title(title, loc="left", pad=16, weight="bold", fontsize=14)
    ax.set_ylabel(ylabel)
    return fig, ax


def save(fig, ax, path):
    ax.legend(loc="best", fontsize=10)
    fig.savefig(path, dpi=155)
    plt.close(fig)

from src.tape import synthetic_tape
from src.maker import fee_stress, make_market

OUT = Path(__file__).resolve().parent / "outputs"


def write_environment(extra):
    import hashlib, json, platform
    import numpy, pandas
    info = {"python": platform.python_version(), "numpy": numpy.__version__,
            "pandas": pandas.__version__, "matplotlib": matplotlib.__version__}
    info.update(extra)
    (OUT / "environment.json").write_text(json.dumps(info, indent=2))


def run():
    OUT.mkdir(exist_ok=True)
    write_environment({"tape": "synthetic, final 4800 of 24000 events per path, "
                               "reference seeds 42-61, additional seeds 100-199"})
    fig, ax = figure("Synthetic replay: first 500 decisions", "Units held")
    records = []
    for seed in range(42, 62):
        path = synthetic_tape(seed=seed).iloc[19200:]
        for skew in [0, 1]:
            a, m = make_market(path, skew=skew)
            records.append(dict(seed=seed, skew=skew, **m))
            if seed == 42:
                a.to_csv(OUT / ["fixed.csv", "skewed.csv"][skew],
                         index=False, float_format="%.10g")
                ax.plot(np.arange(1, 501), a.inventory.iloc[:500], lw=1.5,
                        c=[gray, teal][skew],
                        label=["Fixed quotes", "Inventory-aware"][skew])
    ax.set_xlabel("Decision")
    ax.set_ylim(-13, 14)
    save(fig, ax, OUT / "result.png")
    reps = pd.DataFrame(records)
    means = reps.drop(columns="seed").groupby("skew").mean().reset_index()
    reps.to_csv(OUT / "paired_paths.csv", index=False, float_format="%.10g")
    means.to_csv(OUT / "summary.csv", index=False, float_format="%.10g")
    # Independent random streams, same assumptions. No parameter search.
    rows = []
    for seed in range(100, 200):
        t = synthetic_tape(seed=seed).iloc[19200:]
        for s in (0, 1):
            _, m = make_market(t, skew=s)
            rows.append(dict(seed=seed, skew=s, **m))
    new = pd.DataFrame(rows)
    new.to_csv(OUT / "extra_paths.csv", index=False)
    tables = []
    for group, paths in [("reference", reps), ("additional", new)]:
        costs = fee_stress(paths)
        agg = costs.groupby(["skew", "fee"]).net_ticks.agg(
            paths="size", mean_ticks="mean", median_ticks="median",
            losses=lambda x: int((x < 0).sum()), sd_ticks="std")
        inv = paths.groupby("skew").mean_abs_inventory.mean()
        agg = agg.reset_index()
        agg["mean_abs_inventory"] = agg["skew"].map(inv)
        agg["group"] = group
        tables.append(agg)
    summary = pd.concat(tables, ignore_index=True)
    summary.to_csv(OUT / "fee_stress.csv", index=False)
    print(means.round(4).to_string(index=False))
    print(summary.round(4).to_string(index=False))


if __name__ == "__main__":
    run()
