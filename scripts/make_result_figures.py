"""Draw the result figures from results/expected (no number is typed here) and write figures/FIGURE_MANIFEST.csv.
usage: python scripts/make_result_figures.py [output dir]   Each figure is saved as PDF, SVG and 300-dpi PNG.

Colours are Okabe-Ito and follow the evidence system in every figure; markers and labels repeat the identity.
The only 3D figure shows a set in three coordinates. Result counts are never drawn in perspective."""
import csv
import json
import pathlib
import sys
from fractions import Fraction

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

B = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B / "src"))
from opticare_xai_a.certificate import _minimum, region  # noqa: E402

X = B / "results" / "expected"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else B / "figures"
BOX, MATCH, LATTICE, INK, MUTED, GRID = "#D55E00", "#0072B2", "#009E73", "#222222", "#666666", "#DDDDDD"
plt.rcParams.update({
    "font.size": 8, "font.family": "serif", "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.axisbelow": True, "pdf.fonttype": 42, "svg.hashsalt": "opticare-xai-a", "svg.fonttype": "path"})
MANIFEST = []


def load(name):
    return json.loads((X / f"{name}.json").read_text(encoding="utf8"))


def save(fig, name, sources, caption):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{name}.svg", metadata={"Date": None})
    fig.savefig(OUT / f"{name}.png", dpi=300)
    plt.close(fig)
    MANIFEST.append((name, ";".join(sources), "scripts/make_result_figures.py", caption))


def interval(weights, relations, disclosed=None):
    """Exact range of sum w*x over the box [0,1] with order relations, as computed by the certificate module."""
    ids = list(weights)
    lower, upper = region(ids, 0, 1, relations, disclosed)
    w = {k: Fraction(v) for k, v in weights.items()}
    low = _minimum(w, lower, upper, relations)
    return low, -_minimum({k: -v for k, v in w.items()}, lower, upper, relations)


def fig_region():
    """Three undisclosed values: the box against the part of it that satisfies x1 <= x2 <= x3."""
    w, chain = {"x1": -1, "x2": -1, "x3": 2}, [("x1", "x2"), ("x2", "x3")]
    cases = [("Box only", [], BOX), (r"Box with $x_1\leq x_2\leq x_3$", chain, LATTICE)]
    cube = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    box_faces = [[p for p in cube if p[a] == s] for a in range(3) for s in (0, 1)]
    box_faces = [np.array([f[0], f[1], f[3], f[2]]) for f in box_faces]
    t = np.array([[0, 0, 0], [0, 0, 1], [0, 1, 1], [1, 1, 1]], float)
    tetra = [t[[0, 1, 2]], t[[0, 1, 3]], t[[0, 2, 3]], t[[1, 2, 3]]]
    fig = plt.figure(figsize=(6.3, 3.1))
    for n, (title, rel, colour) in enumerate(cases):
        ax = fig.add_subplot(1, 2, n + 1, projection="3d")
        low, high = interval(w, rel)
        ax.add_collection3d(Poly3DCollection(tetra if rel else box_faces, facecolor=colour, alpha=.22, edgecolor=colour, lw=1.1))
        for a in cube:
            for b in cube:
                if np.abs(a - b).sum() == 1 and tuple(a) < tuple(b):
                    ax.plot(*zip(a, b), color=MUTED, lw=.6, ls=":")
        # plane -x1 - x2 + 2 x3 = 0 inside the cube: corners (0,0,0), (1,0,.5), (1,1,1), (0,1,.5)
        ax.add_collection3d(Poly3DCollection([[(0, 0, 0), (1, 0, .5), (1, 1, 1), (0, 1, .5)]], facecolor="#999999", alpha=.35, edgecolor=INK, lw=.8))
        ax.set(xlim=(0, 1), ylim=(0, 1), zlim=(0, 1), xticks=(0, 1), yticks=(0, 1), zticks=(0, 1))
        ax.set_xlabel("$x_1$", labelpad=-8); ax.set_ylabel("$x_2$", labelpad=-8); ax.set_zlabel("$x_3$", labelpad=-8)
        ax.tick_params(pad=-3); ax.view_init(18, -62); ax.set_box_aspect((1, 1, 1), zoom=.92)
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.pane.set_visible(False)
        ax.set_title(f"{title}\nrange of $-x_1-x_2+2x_3$: [{low}, {high}]", fontsize=8.5)
    fig.subplots_adjust(left=0, right=.97, bottom=.02, top=.86, wspace=.05)
    save(fig, "fig_region3d", ["src/opticare_xai_a/certificate.py"],
         "Constructed illustration, not data. Admissible values of three coordinates; grey: plane where the weighted sum is zero.")


def fig_heatmap():
    """Per-instance saving against the independent box."""
    N, L = load("nrp_followup"), load("lattice_all")
    fig, axes = plt.subplots(2, 1, figsize=(6.3, 2.9))
    for ax, t in zip(axes, "AB"):
        g = N[t]["per_game"]
        q = sorted(g, key=int)
        save_pct = np.array([[100 * (1 - g[i]["matching"] / g[i]["independent"]) for i in q],
                             [100 * (1 - L[t]["per_game"][i]["all"] / g[i]["independent"]) for i in q]])
        ax.imshow(save_pct, cmap="Blues", vmin=0, vmax=60, aspect="auto")
        for (r, c), v in np.ndenumerate(save_pct):
            ax.text(c, r, f"{v:.0f}", ha="center", va="center", fontsize=7.5, color="white" if v > 36 else INK)
        ax.set_xticks(range(len(q)), q); ax.set_yticks((0, 1), ("Matching", "Lattice"))
        ax.set_xticks(np.arange(.5, len(q) - 1), minor=True); ax.set_yticks([.5], minor=True)
        ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="both", length=0)
        ax.spines[:].set_visible(False); ax.set_title(f"Set {t}: disclosures saved against the box (%)", fontsize=8.5, loc="left")
    axes[1].set_xlabel("Benchmark instance")
    fig.tight_layout()
    save(fig, "fig_savings_heatmap", ["results/expected/nrp_followup.json", "results/expected/lattice_all.json"],
         "Disclosures saved against the independent box, per instance (minimum per comparison, summed over six comparisons).")


def fig_relaxation():
    """Totals for the four evidence systems, including the relaxation bounds that beat nesting."""
    rows = (("box", "Box", BOX, "s"), ("lattice", "Lattice", LATTICE, "^"), ("box+LP", "Box + relaxation", BOX, "D"), ("lattice+LP", "Lattice + relaxation", LATTICE, "o"))
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 1.9), sharey=True, sharex=True)
    for ax, t in zip(axes, "AB"):
        T = load(f"lp_bounds_{t}")["totals"]
        for y, (k, _, colour, marker) in enumerate(rows):
            ax.plot((0, T[k]), (y, y), color=colour, lw=2, solid_capstyle="butt")
            ax.plot(T[k], y, marker, color=colour, ms=7, mec="white", mew=1)
            ax.text(T[k] + 11, y, str(T[k]), va="center")
        ax.set_yticks(range(4), [r[1] for r in rows]); ax.set_xlim(0, 365); ax.set_ylim(3.6, -.6)
        ax.set_title(f"Set {t}", fontsize=8.5, loc="left"); ax.set_xlabel("Disclosures needed, all comparisons")
        ax.grid(axis="x", color=GRID, lw=.6); ax.tick_params(length=0); ax.spines["left"].set_visible(False)
    fig.tight_layout()
    save(fig, "fig_relaxation", ["results/expected/lp_bounds_A.json", "results/expected/lp_bounds_B.json"],
         "Minimum disclosures with and without lower bounds from linear relaxations. On these models relaxation bounds save more than nesting.")


def fig_prospective():
    """Runs until certification when values are requested one at a time (valid relations)."""
    ns = (4, 5, 6, 7)
    S = [load(f"prospective_{n}")["summary"] for n in ns]
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    for k, name, colour, marker in (("random", "Random order", BOX, "s"), ("width", "Width rule", MATCH, "o")):
        y = [s[f"closing valid {k} strict"]["mean_runs"] for s in S]
        ax.plot(ns, y, color=colour, marker=marker, lw=2, ms=7, mec="white", mew=1)
        ax.annotate(name, (ns[-1], y[-1]), xytext=(7, 0), textcoords="offset points", va="center")
        ax.annotate(f"{y[-1]:.1f}", (ns[-1], y[-1]), xytext=(0, 7), textcoords="offset points", ha="center", color=MUTED)
    ax.set_xticks(ns); ax.set_xlim(3.8, 8.6); ax.set_ylim(0, None); ax.set_xlabel("Players"); ax.set_ylabel("Mean values requested")
    ax.grid(axis="y", color=GRID, lw=.6); fig.tight_layout()
    save(fig, "fig_prospective", [f"results/expected/prospective_{n}.json" for n in ns],
         "Mean number of coalition values requested before a certificate is issued; synthetic games, closing relations, strict comparisons.")


def fig_wrong_relations():
    """What happens when relations given as evidence are false."""
    d = load("misspecification")["wrong width"]
    total, wrong = d["comparisons"], d["wrong"]
    right = d["certified"] - wrong
    parts = (("Contradiction found, no certificate", total - d["certified"], "#C4C4C4", ""), ("Certificate, correct sign", right, "#555555", ""), ("Certificate, wrong sign", wrong, "#B3001B", "////"))
    fig, ax = plt.subplots(figsize=(6.3, 1.75))
    left = 0
    for name, v, colour, hatch in parts:
        ax.barh(0, v, left=left, color=colour, height=.5, edgecolor="white", lw=1.5, hatch=hatch, label=f"{name}: {v:,} ({100 * v / total:.0f}%)")
        left += v
    ax.set_xlim(0, total); ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.set_xlabel(f"Comparisons under wrong relations (n = {total:,})")
    ax.legend(frameon=False, ncol=1, loc="lower left", bbox_to_anchor=(-.01, .98), fontsize=7.5, handlelength=1.4, labelspacing=.3)
    fig.tight_layout()
    save(fig, "fig_wrong_relations", ["results/expected/misspecification.json"],
         "Outcome of certification under wrong relations, width rule. A false relation is not always detected.")


def fig_scaling():
    """Greedy against optimal disclosure sets in synthetic monotone games."""
    R = load("scale_monotone")["rows"]
    pts = {}
    for r in R:
        pts[(r["milp"], r["greedy"])] = pts.get((r["milp"], r["greedy"]), 0) + 1
    m = max(max(p) for p in pts) * 1.06
    fig, ax = plt.subplots(figsize=(3.4, 3))
    ax.plot((0, m), (0, m), color=MUTED, lw=.8, ls="--")
    ax.scatter(*zip(*pts), s=[22 + 16 * (c - 1) for c in pts.values()], color=MATCH, edgecolors="white", linewidths=.8, zorder=3)
    same = sum(r["milp"] == r["greedy"] for r in R)
    ax.text(.04, .96, f"greedy = optimal in {same} of {len(R)} games\nlargest ratio {max(r['greedy'] / r['milp'] for r in R):.2f}", transform=ax.transAxes, va="top", fontsize=7.5)
    ax.set(xlim=(0, m), ylim=(0, m), aspect="equal", xlabel="Optimal number of disclosures", ylabel="Greedy number of disclosures")
    ax.grid(color=GRID, lw=.6); fig.tight_layout()
    save(fig, "fig_greedy_optimal", ["results/expected/scale_monotone.json"],
         "Greedy against optimal disclosure sets, synthetic monotone games with five to eight players; larger marks are coinciding games.")


if __name__ == "__main__":
    for f in (fig_region, fig_heatmap, fig_relaxation, fig_prospective, fig_wrong_relations, fig_scaling):
        f()
    MANIFEST.append(("fig_nrp", "results/expected/nrp_followup.json;results/expected/lattice_all.json", "scripts/build_artifacts.py", "Disclosures per benchmark instance (manuscript Figure 2)."))
    with open(OUT / "FIGURE_MANIFEST.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(("figure", "source", "script", "caption"))
        w.writerows(MANIFEST)
    print(len(MANIFEST) - 1, "figures drawn")
