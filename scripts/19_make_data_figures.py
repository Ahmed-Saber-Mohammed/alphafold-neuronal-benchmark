#!/usr/bin/env python3
"""
19_make_data_figures.py

The three figures that need NO predictions. Everything here is computed from the
dataset, the homology measurement and the arrangement self-test, all of which exist
before a single model is run -- so the paper can carry real figures while the
prediction arms are still going.

  figA_dataset_and_leakage.png   composition, release dates against both cutoffs
  figB_training_homology.png     homology to the training window (the H5 result)
  figC_arrangement_validation.png  the arrangement measure recovering known errors

Figure C runs the real self-test and plots the rows it computes, rather than any
number typed in here.

Colours: slots 1-3 of the validated categorical palette (#257de0, #f47230, #00b894),
which clear the all-pairs CVD and normal-vision floors on white. These are print
figures, so every series also carries a distinct marker or hatch -- identity is never
colour alone, and the figures survive greyscale printing.

Usage:
    .venv/bin/python scripts/19_make_data_figures.py
"""
import importlib.util as _iu
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIGS = ROOT / "figures"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#d8d8d8"
CUTOFFS = {"v2.2": "2018-04-30", "v2.3 / AF3": "2021-09-30"}

plt.rcParams.update({
    "font.size": 7.5, "axes.labelsize": 8, "axes.titlesize": 8.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.edgecolor": INK2, "axes.linewidth": 0.6,
    "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "figure.dpi": 400, "savefig.dpi": 400, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRID, "grid.linewidth": 0.5,
})


def _tidy(ax):
    ax.grid(axis="y", alpha=0.7, zorder=0)
    ax.set_axisbelow(True)


# --------------------------------------------------------------------------
def fig_dataset_and_leakage(bs):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 2.9),
                                   gridspec_kw={"width_ratios": [1.35, 1]})

    d = bs.copy()
    d["release"] = pd.to_datetime(d.release_date)
    d = d.sort_values("release")
    isA = d["set"] == "A_leakage_free"

    for mask, colour, marker, label in [
            (isA, BLUE, "o", "Set A (leakage-free for v2.3/AF3)"),
            (~isA, ORANGE, "s", "Set B (training overlap)")]:
        sub = d[mask]
        ax1.scatter(sub.release, sub.total_len, s=26, c=colour, marker=marker,
                    edgecolors="white", linewidths=0.7, label=label, zorder=3)

    for name, date in CUTOFFS.items():
        x = pd.Timestamp(date)
        ax1.axvline(x, color=INK2, ls="--", lw=0.8, zorder=2)
        ax1.annotate(f"{name} cutoff", xy=(x, ax1.get_ylim()[0]),
                     xytext=(3, 3), textcoords="offset points",
                     va="bottom", ha="left", fontsize=6.3, color=INK2,
                     rotation=90)

    ax1.set_xlabel("PDB release date")
    ax1.set_ylabel("complex length (residues)")
    ax1.set_title("(a) Release date against the documented cutoffs", loc="left")
    ax1.legend(loc="upper left", frameon=False, handletextpad=0.4)
    _tidy(ax1)
    for lab in ax1.get_xticklabels():
        lab.set_rotation(30)
        lab.set_ha("right")

    fam = (d.groupby(["family", "set"]).size().unstack(fill_value=0)
           .reindex(columns=["A_leakage_free", "B_training_overlap"], fill_value=0))
    fam = fam.loc[fam.sum(axis=1).sort_values().index]
    y = np.arange(len(fam))
    ax2.barh(y, fam["A_leakage_free"], color=BLUE, height=0.62,
             label="Set A", zorder=3)
    ax2.barh(y, fam["B_training_overlap"], left=fam["A_leakage_free"],
             color=ORANGE, height=0.62, hatch="///", edgecolor="white",
             linewidth=0.6, label="Set B", zorder=3)
    for i, tot in enumerate(fam.sum(axis=1)):
        ax2.text(tot + 0.12, i, str(int(tot)), va="center", fontsize=6.5, color=INK2)
    ax2.set_yticks(y)
    ax2.set_yticklabels([f.replace("_", " ") for f in fam.index], fontsize=6.5)
    ax2.set_xlabel("complexes")
    ax2.set_title("(b) Families (Set B capped at two per family; Set A uncapped)",
                  loc="left", fontsize=7.6)
    ax2.legend(loc="lower right", frameon=False)
    ax2.grid(axis="x", alpha=0.7, zorder=0)
    ax2.set_axisbelow(True)

    fig.tight_layout()
    out = FIGS / "figA_dataset_and_leakage.png"
    fig.savefig(out)
    plt.close(fig)
    return out


# --------------------------------------------------------------------------
def fig_training_homology(hom):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 2.8))

    rows = []
    for win in sorted(hom.window.unique()):
        for s, lbl in [("A_leakage_free", "Set A"), ("B_training_overlap", "Set B")]:
            sub = hom[(hom.window == win) & (hom["set"] == s)]
            if len(sub):
                rows.append({"window": win, "set": lbl,
                             "frac": sub.homologous_complex_in_window.mean(),
                             "k": int(sub.homologous_complex_in_window.sum()),
                             "n": len(sub)})
    r = pd.DataFrame(rows)
    wins = sorted(r.window.unique())
    x = np.arange(len(wins))
    w = 0.36
    for i, (lbl, colour, hatch) in enumerate([("Set A", BLUE, None),
                                              ("Set B", ORANGE, "///")]):
        sub = r[r["set"] == lbl].set_index("window").reindex(wins)
        ax1.bar(x + (i - 0.5) * w, sub.frac, w, color=colour, hatch=hatch,
                edgecolor="white", linewidth=0.6, label=lbl, zorder=3)
        for xi, (f, k, n) in zip(x, zip(sub.frac, sub.k, sub.n)):
            if np.isfinite(f):
                ax1.text(xi + (i - 0.5) * w, f + 0.025, f"{int(k)}/{int(n)}",
                         ha="center", fontsize=6.4, color=INK)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"PDB as it stood\nat {w_.replace('pre', '')}" for w_ in wins])
    ax1.set_ylim(0, 1.18)
    ax1.set_ylabel("fraction with a homologous complex")
    ax1.set_title("(a) A homologous complex was already available", loc="left")
    ax1.legend(loc="upper left", frameon=False)
    _tidy(ax1)

    late = hom[hom.window == wins[-1]]
    for i, (s, lbl, colour, marker) in enumerate([
            ("A_leakage_free", "Set A", BLUE, "o"),
            ("B_training_overlap", "Set B", ORANGE, "s")]):
        v = late.loc[late["set"] == s, "min_over_entities_max_ident"].dropna().values
        jitter = (np.random.default_rng(0).random(len(v)) - 0.5) * 0.22
        ax2.scatter(np.full(len(v), i) + jitter, v, s=24, c=colour, marker=marker,
                    edgecolors="white", linewidths=0.7, zorder=3, label=lbl)
        if len(v):
            ax2.hlines(np.median(v), i - 0.28, i + 0.28, color=INK, lw=1.4, zorder=4)
            ax2.text(i + 0.33, np.median(v), f"median {np.median(v):.3f}",
                     va="center", fontsize=6.4, color=INK)
    ax2.axhline(0.30, color=INK2, ls=":", lw=0.9)
    ax2.text(-0.42, 0.315, "0.30 homology threshold", fontsize=6.3, color=INK2)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["Set A", "Set B"])
    ax2.set_xlim(-0.5, 1.75)
    ax2.set_ylim(0, 1.06)
    ax2.set_ylabel("identity of the least-known chain")
    ax2.set_title("(b) Even the hardest chain of each complex", loc="left")
    _tidy(ax2)

    fig.tight_layout()
    out = FIGS / "figB_training_homology.png"
    fig.savefig(out)
    plt.close(fig)
    return out


# --------------------------------------------------------------------------
def fig_arrangement_validation(rot, bend):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 2.8))

    ap = np.array([r["applied_deg"] for r in rot], float)
    rc = np.array([r["recovered_deg"] for r in rot], float)
    tm = np.array([r["chain_tm_min"] for r in rot], float)

    lim = max(ap.max(), rc.max()) * 1.12
    ax1.plot([0, lim], [0, lim], color=INK2, ls="--", lw=0.8, zorder=2)
    ax1.text(lim * 0.52, lim * 0.56, "exact recovery", fontsize=6.3, color=INK2,
             ha="left", rotation=38, rotation_mode="anchor")
    ax1.scatter(ap, rc, s=34, c=BLUE, marker="o", edgecolors="white",
                linewidths=0.8, zorder=3)
    # One statement rather than the same number on every point: the per-chain TM is
    # identical throughout, and that constancy IS the result worth stating.
    ax1.text(0.03, 0.93,
             f"per-chain TM-score stays {tm.min():.2f}-{tm.max():.2f} at every point:\n"
             f"the folds are perfect, only the placement is wrong",
             transform=ax1.transAxes, fontsize=6.4, color=INK, va="top")
    ax1.set_xlabel("rotation applied to one chain (degrees)")
    ax1.set_ylabel("rotation recovered (degrees)")
    ax1.set_title("(a) Inter-chain arrangement error is recovered exactly", loc="left")
    _tidy(ax1)

    bd = np.array([r["bend_deg"] for r in bend], float)
    series = [("whole chain", "whole_chain_rmsd_A", ORANGE, "s", None),
              ("200-residue windows", "w200", AQUA, "^", None),
              ("50-residue windows", "w50", BLUE, "o", None)]
    for lbl, key, colour, marker, _ in series:
        v = np.array([r[key] for r in bend], float)
        ax2.plot(bd, v, color=colour, lw=1.6, marker=marker, ms=5,
                 markeredgecolor="white", markeredgewidth=0.7, label=lbl, zorder=3)
    ax2.set_xlabel("hinge bend applied within one chain (degrees)")
    ax2.set_ylabel(r"median RMSD ($\AA$)")
    ax2.set_title("(b) Local structure stays right while the chain bends", loc="left")
    ax2.legend(loc="upper left", frameon=False)
    _tidy(ax2)

    fig.tight_layout()
    out = FIGS / "figC_arrangement_validation.png"
    fig.savefig(out)
    plt.close(fig)
    return out


# --------------------------------------------------------------------------
def main():
    FIGS.mkdir(exist_ok=True)
    bs = pd.read_csv(DATA / "benchmark_set.csv")
    hom_path = DATA / "training_window_homology.csv"
    if not hom_path.exists():
        sys.exit("missing training_window_homology.csv -- run scripts/14b first")
    hom = pd.read_csv(hom_path)

    made = [fig_dataset_and_leakage(bs), fig_training_homology(hom)]

    # Figure C: run the real self-test and plot exactly the rows it computes.
    spec = _iu.spec_from_file_location(
        "arrangement", ROOT / "scripts" / "15_arrangement_error.py")
    arr = _iu.module_from_spec(spec)
    spec.loader.exec_module(arr)
    collected = {}
    print("running the arrangement self-test to source Figure C ...")
    rc = arr.self_test(collect=collected)
    if rc != 0:
        sys.exit("self-test FAILED -- not drawing a validation figure from a "
                 "measurement that does not validate")
    if collected.get("rotation") and collected.get("bend"):
        made.append(fig_arrangement_validation(collected["rotation"],
                                               collected["bend"]))
    else:
        print("note: self-test produced no rows; Figure C skipped")

    print()
    for p in made:
        print(f"  wrote {p.relative_to(ROOT)}  ({p.stat().st_size/1024:.0f} KB)")
    print(f"\n{len(made)} figure(s). None of these need any prediction.")


if __name__ == "__main__":
    main()
