"""Regenerate vector figures from the verified R35 archive (python -I make_figures.py <results.json> <milp_results.json> <game_summary.csv>)."""
import json, sys, csv, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = json.load(open(sys.argv[1]))['rows']; M = json.load(open(sys.argv[2])); G = list(csv.DictReader(open(sys.argv[3])))
out = pathlib.Path("figures"); out.mkdir(exist_ok=True)
plt.rcParams.update({"font.size": 9, "font.family": "serif", "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
C = {"Independent": ("#4d4d4d", ""), "Coupled": ("#bdbdbd", "//")}
def bars(name, labels, series, names, ylabel, xlabel):
    fig, ax = plt.subplots(figsize=(5.2, 2.9))
    for j, (y, nm) in enumerate(zip(series, names)):
        col, h = C.get(nm, (["#4d4d4d", "#bdbdbd"][j], ["", "//"][j]))
        b = ax.bar([i+(j-.5)*.36 for i in range(len(labels))], y, .34, color=col, hatch=h, edgecolor="black", linewidth=.6, label=nm)
        ax.bar_label(b, padding=2, fontsize=8)
    ax.set_xticks(range(len(labels)), labels); ax.set_ylabel(ylabel); ax.set_xlabel(xlabel)
    ax.set_ylim(0, max(map(max, series))*1.22); ax.legend(frameon=False, loc="upper left"); fig.tight_layout(); fig.savefig(out/f"{name}.pdf"); plt.close(fig)
S = lambda f, k: sum(x[k][0] for x in R if f(x))
bars("fig_relation", ["Strict rankings\n(51 pairs)", "Exact ties\n(39 pairs)", "All\n(90 pairs)"],
     [[S(f, k) for f in (lambda x: x['truth'] != '0', lambda x: x['truth'] == '0', lambda x: True)] for k in ('independent', 'coupled')],
     ["Independent", "Coupled"], "Summed per-pair disclosures", "Target relation")
bars("fig_size", ["2 players", "3 players", "4 players"], [[S(lambda x, n=n: x['game'][2] == n, k) for n in (2, 3, 4)] for k in ('independent', 'coupled')],
     ["Independent", "Coupled"], "Summed per-pair disclosures", "Game size")
s = M['summary']
bars("fig_solver", ["Match", "Wrong optimal", "Nonoptimal"], [[d['agree'], d['optimal']-d['agree'], d['n']-d['optimal']] for d in (s['True'], s['False'])],
     ["Presolve on", "Presolve off"], "Matrix calls (of 144)", "Outcome against archived oracle")
# per-game saving map: rows = (tasks, mix), columns = players
import numpy as np
rows = sorted({(g['tasks'], g['mix']) for g in G}); cols = [2, 3, 4]
A = np.array([[next(int(g['saved']) for g in G if (g['tasks'], g['mix']) == r and int(g['players']) == c) for c in cols] for r in rows])
fig, ax = plt.subplots(figsize=(4.4, 3.2)); im = ax.imshow(A, cmap="Greys", vmin=0, vmax=4, aspect="auto")
for i in range(A.shape[0]):
    for j in range(A.shape[1]): ax.text(j, i, A[i, j], ha="center", va="center", color="white" if A[i, j] > 2 else "black", fontsize=8)
ax.set_xticks(range(3), ["2", "3", "4"]); ax.set_yticks(range(len(rows)), [f"{t} tasks, {m.replace('_', '+')}" for t, m in rows]); ax.set_xlabel("Players in the game"); ax.set_title("Disclosures saved by coupling", fontsize=9)
fig.colorbar(im, ax=ax, ticks=[0, 2, 4], shrink=.8); fig.tight_layout(); fig.savefig(out/"fig_games.pdf"); plt.close(fig)
print("ok", A.sum())
