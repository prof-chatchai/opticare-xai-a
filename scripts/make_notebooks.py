"""Write notebooks 00-08, execute them as a check and store them without outputs (each reads files, recomputes something small and asserts it). usage: make_notebooks.py [prefix]"""
import nbformat as nb, pathlib, sys
from nbclient import NotebookClient
B = pathlib.Path(__file__).resolve().parents[1]
H = "import json, sys, pathlib\nB = pathlib.Path.cwd().parent; sys.path.insert(0, str(B / 'scripts'))\nload = lambda p: json.load(open(B / p, encoding='utf8'))\nfrom nrp_followup import weights, bounds, ok, SUB\nHAVE = (B / 'data/nrp/nrp_v2_merged.json').exists()\n"
N = {
"00_overview": ("# Overview and environment\nCounts how many exact coalition values certify a pairwise Shapley ranking. The archived 27-game evidence is **not** included (rights under review), so the totals 505 and 481 cannot be reproduced from this package alone.",
 ["import scipy, numpy\nprint(sys.version.split()[0], scipy.__version__, numpy.__version__)\nassert scipy.__version__ != '1.17.0', 'this release bundles a solver version with a presolve defect'"]),
"01_data": ("# Coalition values\nSixteen optimal penalties per game, built from public nurse-rostering instances with a reduced model. The checks cover completeness and nesting.",
 ["for f in ('nrp_gap0_merged', 'nrp_v2_merged'):\n    G = load(f'data/nrp/{f}.json')\n    for g, d in G.items():\n        v = [round(d[str(S)][0]) for S in range(16)]\n        assert all(v[S] <= v[S | 1 << k] for S in range(16) for k in range(4)), g\n    print(f, len(G), 'games, nesting holds:', sorted(G, key=int))",
  "F = {k: x for i in range(1, 5) for k, x in load(f'results/expected/feas_{i}.json').items() if k != 'scipy'}\nprint('instances infeasible in Set A:', {k: x['A'] for k, x in F.items() if x['A']})"]),
"02_theory": ("# Closed form and submodularity\nTests the closed form for monotone games on one worked comparison, and submodularity on random games. These are checks, not proofs.",
 ["v = [round(load('data/nrp/nrp_v2_merged.json')['1'][str(S)][0]) for S in range(16)]\nP, M = weights(4, 0, 3)\nprint([x / 6 for x in bounds(P, M, v, v[0], v[15], [7, 8, 10], SUB)])\nassert bounds(P, M, v, v[0], v[15], [7, 8, 10], SUB)[1] == -37 * 6",
  "r = load('results/expected/r35_checks.json'); print(r['submodular_tests'], 'tests,', r['submodular_violations'], 'violations'); assert r['submodular_violations'] == 0"]),
"03_per_pair_counts": ("# Minimum disclosures per comparison\nThe lattice minimum allows every coalition. If only coalitions with a nonzero coefficient may be disclosed, two exact ties need eight values instead of six.",
 ["L = load('results/expected/lattice_all.json'); N = load('results/expected/nrp_followup.json')\nfor t in 'AB':\n    print(t, [N[t]['totals'][s]['minimum'] for s in ('independent', 'matching')], L[t]['all'], 'supported only:', L[t]['supported'])\nassert (L['A']['all'], L['B']['all'], L['B']['supported']) == (200, 198, 202)",
  "import itertools\nv = [round(load('data/nrp/nrp_v2_merged.json')['11'][str(S)][0]) for S in range(16)]; P, M = weights(4, 0, 3)\ncert = lambda r: [Q for Q in itertools.combinations(range(1, 15), r) if ok(*bounds(P, M, v, v[0], v[15], Q, SUB), 0)]\nprint('five values:', cert(5), ' six values:', cert(6)); assert not cert(5) and cert(6)"]),
"04_joint_and_online": ("# Joint certificates and online policies\nOne disclosure set for all six comparisons of a game, and policies that do not know the values.",
 ["L = load('results/expected/lattice_all.json'); N = load('results/expected/nrp_followup.json')\nfor t in 'AB':\n    T = N[t]['totals']; print(t, 'joint', T['independent']['joint'], T['matching']['joint'], L[t]['joint'], '| online greedy', [T[s]['online'] for s in T], '| random', [T[s]['rnd'] for s in T])\nassert (L['A']['joint'], L['B']['joint']) == (83, 80)"]),
"05_scaling": ("# Synthetic monotone games\nWeighted coverage functions with five to eight players. They have no workforce meaning.",
 ["S = load('results/expected/scale_monotone.json')['rows']\nfor n in (5, 6, 7, 8):\n    q = [r for r in S if r['n'] == n]; print(n, len(q), 'mean', sum(r['milp'] for r in q) / len(q), 'worst greedy ratio', round(max(r['greedy'] / r['milp'] for r in q), 2))\nassert all(r['optimal'] for r in S)"]),
"06_figure_and_claims": ("# Figure and claim matrix\nPer-instance counts, and the list of manuscript numbers that `verify.py` compares with the result files.",
 ["import matplotlib.pyplot as plt\nL = load('results/expected/lattice_all.json'); N = load('results/expected/nrp_followup.json')\nf, ax = plt.subplots(1, 2, figsize=(7, 2.8), sharey=True)\nfor a, t in zip(ax, 'AB'):\n    g = N[t]['per_game']; q = sorted(g, key=int)\n    a.plot(q, [g[x]['independent'] for x in q], 's', color='#D55E00', label='box'); a.plot(q, [g[x]['matching'] for x in q], 'o', color='#0072B2', label='matching'); a.plot(q, [L[t]['per_game'][x]['all'] for x in q], '^', color='#009E73', label='lattice')\n    a.set_title('Set ' + t); a.set_xlabel('Instance'); a.set_ylim(0, 40)\nax[0].set_ylabel('Disclosures (six pairs)'); ax[1].legend(fontsize=7); plt.show()",
  "import csv\nR = list(csv.DictReader(open(B / 'evidence/claims.csv', encoding='utf8'))); print(len(R), 'claims; missing in text:', [r['claim_id'] for r in R if r['in_text'] != 'YES'])"]),
"07_prospective_and_relaxations": ("# Valid and wrong relations, and relaxation bounds\nCoverage, conditional error and abstention are reported separately. Resampling whole games shows how imprecise the error rate is. The second part compares nesting with bounds from linear relaxations.",
 ["M = load('results/expected/misspecification.json')\nfor k, d in M.items(): print(f\"{k:13s} coverage {d['coverage']:.3f}  conditional error {d['conditional_error']:.3f}  abstention {d['abstention']:.3f}\")\nd = M['wrong width']; print('games:', d['games'], ' with a wrong certificate:', d['games_with_a_wrong_certificate'], ' 95% range:', d['cond_error_ci95_game_bootstrap'])\nassert (d['certified'], d['wrong'], M['valid width']['wrong']) == (293, 75, 0)",
  "for t in 'AB': print(t, load(f'results/expected/lp_bounds_{t}.json')['totals'])"]),
"08_figures": ("# Result figures\nRuns `scripts/make_result_figures.py` into a temporary folder and shows the figures. Every number comes from `results/expected`.",
 ["import subprocess, tempfile, csv\nfrom IPython.display import Image, Markdown, display\nT = pathlib.Path(tempfile.mkdtemp())\nsubprocess.run([sys.executable, str(B / 'scripts/make_result_figures.py'), str(T)], check=True)\nfor r in csv.DictReader(open(T / 'FIGURE_MANIFEST.csv', encoding='utf8')):\n    if (T / (r['figure'] + '.png')).exists(): display(Markdown(r['caption']), Image(T / (r['figure'] + '.png'), width=700))"]),
}
def guard(c):
    if "data/nrp" not in c: return c
    return "if HAVE:\n" + "\n".join("    " + x for x in c.split("\n")) + "\nelse:\n    print('SKIPPED: data/nrp is not distributed')"
for k, (md, code) in N.items():
    if len(sys.argv) > 1 and not k.startswith(tuple(sys.argv[1:])): continue
    b = nb.v4.new_notebook(cells=[nb.v4.new_markdown_cell(md), nb.v4.new_code_cell(H)] + [nb.v4.new_code_cell(guard(c)) for c in code], metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python")))
    NotebookClient(b, timeout=100, kernel_name="python3", resources=dict(metadata=dict(path=str(B / "notebooks")))).execute()
    for i, c in enumerate(b.cells):
        c.id = f"cell-{i}"; c.metadata.pop("execution", None)
        if c.cell_type == "code": c.outputs, c.execution_count = [], None
    b.metadata.pop("language_info", None)
    nb.write(b, B / "notebooks" / f"{k}.ipynb"); print(k, "executed", flush=True)
