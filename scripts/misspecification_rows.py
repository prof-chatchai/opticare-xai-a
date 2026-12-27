"""same seeds and code as prospective_study.py; reports coverage, conditional error, abstention per game cluster.
usage: misspecification_rows.py <n> <games> <out.json>"""
import sys, json, math, random, itertools as it, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from prospective_study import game, run
n, games, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; rng = random.Random(100 + n); rows = []; f = math.factorial
for kind in ("closing", "mixed", "tie"):
    for g in range(games):
        x, flip, _ = game(rng, n, kind)
        for i, j in it.combinations(range(n), 2):
            if kind == "tie" and (i, j) != (0, 1): continue
            d = sum((1 if s >> i & 1 else -1) * f(bin(s).count("1") - 1) * f(n - 1 - bin(s).count("1")) * x[s] for s in range(1 << n) if (s >> i & 1) != (s >> j & 1))
            truth = "POSITIVE" if d > 0 else "NEGATIVE" if d < 0 else "TIE"
            for lab, fl in (("valid", flip), ("wrong", 0)):
                if lab == "wrong" and kind != "mixed": continue
                for pol in ("width", "random"):
                    v, q, _c = run(x, fl, n, i, j, pol, rng); rows.append([kind, lab, pol, g, i % 2, j % 2, truth, v, len(q)])
json.dump(rows, open(out, "w")); print(n, len(rows))
