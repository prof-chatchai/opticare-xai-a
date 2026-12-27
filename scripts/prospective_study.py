"""Prospective certification on constructed shortest-path games: larger games, nonmonotone games, ties, refusal, wrong evidence.

Player k either closes an arc set (cost can only rise) or opens one (cost can only fall). The order relations therefore
hold by construction, before any run. Two runs supply the box: every closing player active with no opening player, and
the reverse. The rule sees only disclosed values. The generator sizes were chosen by the share of tied comparisons alone,
after a pilot with sparser games gave mostly flat games with a zero-width box. These are constructed games, not workforce data.
usage: prospective_study.py <n> <games> <out.json>"""
import heapq, itertools as it, json, math, random, statistics as st, sys, time

def dist(nv, arcs):
    adj = {}
    for a, b, c in arcs: adj.setdefault(a, []).append((b, c))
    d, h = {0: 0}, [(0, 0)]
    while h:
        c, u = heapq.heappop(h)
        if u == nv - 1: return c
        if c > d[u]: continue
        for v, e in adj.get(u, ()):
            if c + e < d.get(v, 10**9): d[v] = c + e; heapq.heappush(h, (c + e, v))

def game(rng, n, kind):
    nv = 8; base = [(0, nv - 1, 90)]; extra = [[] for _ in range(n)]
    rnd = lambda: (rng.randrange(nv - 1), rng.randrange(1, nv), rng.randint(2, 30))
    opens = [kind == "mixed" and k % 2 == 1 for k in range(n)]; base += [rnd() for _ in range(8)]
    for k in range(n): extra[k] = [rnd() for _ in range(8)]
    if kind == "tie": extra[1] = list(extra[0])
    flip = sum(1 << k for k in range(n) if opens[k]); t = time.perf_counter()
    x = [dist(nv, base + [a for k in range(n) if (s >> k & 1) ^ (not opens[k]) for a in extra[k]]) for s in range(1 << n)]
    return x, flip, (time.perf_counter() - t) / (1 << n)

def run(x, order_flip, n, i, j, policy, rng):
    """Order: s precedes t if s^flip is a subset of t^flip. Returns verdict, disclosed set, contradiction flag, checking time."""
    f = math.factorial; w = {}
    for s in range(1 << n):
        if (s >> i & 1) != (s >> j & 1): h = bin(s).count("1"); w[s] = f(h - 1) * f(n - 1 - h) * (1 if s >> i & 1 else -1)
    lo_c, hi_c = order_flip, (1 << n) - 1 ^ order_flip   # transformed bottom and top
    if x[lo_c] > x[hi_c]: return "CONTRADICTION", {lo_c, hi_c}, 0.
    lo = dict.fromkeys(w, x[lo_c]); hi = dict.fromkeys(w, x[hi_c]); shown = {lo_c, hi_c}; clock = 0.
    for s in shown & set(w): lo[s] = hi[s] = x[s]
    while True:
        t = time.perf_counter()
        L = sum(c * (lo[s] if c > 0 else hi[s]) for s, c in w.items()); U = sum(c * (hi[s] if c > 0 else lo[s]) for s, c in w.items())
        v = "POSITIVE" if L > 0 else "NEGATIVE" if U < 0 else "TIE" if L == U == 0 else None
        if v: return v, shown, clock + time.perf_counter() - t
        wide = [s for s in w if lo[s] < hi[s]]
        s = max(wide, key=lambda s: (abs(w[s]) * (hi[s] - lo[s]), -s)) if policy == "width" else rng.choice(wide)
        if not lo[s] <= x[s] <= hi[s]: return "CONTRADICTION", shown | {s}, clock
        shown.add(s); p = s ^ order_flip
        for r in w:
            q = r ^ order_flip
            if p & q == p: lo[r] = max(lo[r], x[s])
            if p & q == q: hi[r] = min(hi[r], x[s])
        if any(lo[r] > hi[r] for r in w): return "CONTRADICTION", shown, clock
        clock += time.perf_counter() - t

def main():
    n, games, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; rng = random.Random(100 + n); rows = []
    for kind in ("closing", "mixed", "tie"):
        for g in range(games):
            x, flip, sec = game(rng, n, kind)
            for i, j in it.combinations(range(n), 2):
                if kind == "tie" and (i, j) != (0, 1): continue
                d = sum((1 if s >> i & 1 else -1) * math.factorial(bin(s).count("1") - 1) * math.factorial(n - 1 - bin(s).count("1")) * x[s] for s in range(1 << n) if (s >> i & 1) != (s >> j & 1))
                truth = "POSITIVE" if d > 0 else "NEGATIVE" if d < 0 else "TIE"
                for label, fl in (("valid", flip), ("wrong", 0)):
                    if label == "wrong" and kind != "mixed": continue
                    for pol in ("width", "random"):
                        v, q, clock = run(x, fl, n, i, j, pol, rng)
                        rows.append(dict(kind=kind, evidence=label, policy=pol, game=g, truth=truth, verdict=v, runs=len(q), check_s=clock, solve_s=sec))
    full = 1 << (n - 1); summ = {}
    for key in sorted({(r["kind"], r["evidence"], r["policy"], c) for r in rows for c in ("strict", "tied")}):
        z = [r for r in rows if (r["kind"], r["evidence"], r["policy"]) == key[:3] and (r["truth"] == "TIE") == (key[3] == "tied")]; c = [r for r in z if r["verdict"] != "CONTRADICTION"]
        lim = full // 2
        if not z: continue
        summ[" ".join(key)] = dict(comparisons=len(z), contradictions=len(z) - len(c), certified=len(c), incorrect=sum(r["verdict"] != r["truth"] for r in c),
            mean_runs=round(st.mean(r["runs"] for r in c), 2) if c else None, median_runs=st.median(r["runs"] for r in c) if c else None, max_runs=max((r["runs"] for r in c), default=None), all_supported=full, more_than_all_supported=sum(r["runs"] > full for r in c),
            refused_at_half_budget=sum(r["runs"] > lim for r in c), mean_check_ms=round(1e3 * st.mean(r["check_s"] for r in z), 3), mean_solve_ms=round(1e3 * st.mean(r["solve_s"] for r in z), 3))
    json.dump(dict(n=n, games_per_kind=games, summary=summ), open(out, "w"), indent=1)
    for k, v in summ.items(): print(n, k, v)
if __name__ == "__main__":
    main()
