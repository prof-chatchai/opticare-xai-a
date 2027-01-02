"""Falsification harness for the hardness result on incomplete monotone / superadditive games.

Part 1 (embedding): for a graph G of maximum degree 3, build the chosen k-subsets of [l]
  (l = 2B+3, k = B+1) and check exhaustively over all pairs that they induce, in the Johnson
  graph J(l,k), exactly an even subdivision G' of G. Also check VC(G') = VC(G) + sum(s_e).
Part 2 (game): for induced triangle-free subgraphs H of J(l,k), l = 2k+1 small, build the full
  2^n table (n = l+2) and check, in rational arithmetic and over ALL monotonicity and ALL
  superadditivity constraints, that the claimed minimiser is feasible, that the claimed lower
  bounds are implied, and that the least certifying set within budget b exists iff VC(H) <= b.
Part 3 (LP cross-check): the same minima from HiGHS over the full superadditive region.
No random instance is a proof; the proof is in the manuscript.
"""
import itertools, json, random, sys, time
from fractions import Fraction as F
from math import comb, ceil, log2

R = random.Random(20261226)


# ---------- Part 1 ----------
def lam(x):
    return max(1, ceil(log2(x))) if x > 1 else 1


def code(v, L):
    t = [(v >> s) & 1 for s in range(L)]
    c = [1 - s for s in t]
    return t + c + t + c


def embed(nv, edges):
    Lv, Le = lam(nv), lam(len(edges))
    col = {}
    for e in edges:  # greedy proper edge colouring, at most 5 colours for max degree 3
        used = {col[f] for f in col if set(f) & set(e)}
        col[e] = min(c for c in range(5) if c not in used)
    q, q2 = 4 * Lv, 4 * Le
    B = q + 5 + q2

    def pt(X, W, tr):  # dual rail bits plus one trit -> k-subset
        bits = list(X) + list(W)
        return frozenset([2 * p + b for p, b in enumerate(bits)] + [2 * B + tr])

    zero = [0] * (5 + q2)
    pts = {}   # point -> name
    want = set()
    s = {}
    for u in range(nv):
        pts[pt(code(u, Lv), zero, 0)] = ("v", u)
    assert len(pts) == nv
    for idx, e in enumerate(edges):
        u, w = e
        full = [int(c == col[e]) for c in range(5)] + code(idx, Le)
        order = [p for p, b in enumerate(full) if b]     # port bit first
        X, W, tr = code(u, Lv), list(zero), 0
        path = [pt(X, W, tr)]
        for p in order:
            W[p] = 1; path.append(pt(X, W, tr))
        diff = [p for p in range(q) if X[p] != code(w, Lv)[p]]
        assert len(diff) >= 4 and len(diff) % 2 == 0
        for r, p in enumerate(diff):
            if r == 0:
                tr = 1; path.append(pt(X, W, tr))
            if r == 1:
                tr = 2; path.append(pt(X, W, tr))
            X[p] ^= 1; path.append(pt(X, W, tr))
            if r == 1:
                tr = 0; path.append(pt(X, W, tr))
        for p in reversed(order):
            W[p] = 0; path.append(pt(X, W, tr))
        assert path[-1] == pt(code(w, Lv), zero, 0)
        inner = path[1:-1]
        assert len(inner) % 2 == 0
        s[e] = len(inner) // 2
        for r, P in enumerate(inner):
            assert P not in pts, "collision"
            pts[P] = ("p", idx, r)
        want |= {frozenset(x) for x in zip(path, path[1:])}
    return B, pts, want, s


def induced_ok(B, pts, want):
    k = B + 1
    P = list(pts)
    assert all(len(p) == k for p in P)
    for a, b in itertools.combinations(P, 2):
        if (len(a & b) == k - 1) != (frozenset((a, b)) in want):
            return False
    unions = {a | b for a, b in map(tuple, want)}
    if len(unions) != len(want):
        return False
    return all(sum(p < Z for p in P) == 2 for Z in unions)


def vc(nv, edges):
    for r in range(nv + 1):
        for S in itertools.combinations(range(nv), r):
            if all(a in S or b in S for a, b in edges):
                return r


def vc_subdivided(nv, edges, s):
    """Exact: enumerate branch vertices; each path of 2s inner vertices solved by a DP."""
    def path(m, a, b):  # m inner vertices, endpoints in cover?
        cur = {a: 0}
        for _ in range(m):
            nxt = {}
            for st, c in cur.items():
                for t in (0, 1):
                    if st or t:
                        nxt[t] = min(nxt.get(t, 10**9), c + t)
            cur = nxt
        return min(c for st, c in cur.items() if st or b)
    best = 10**9
    for mask in range(1 << nv):
        c = bin(mask).count("1")
        for e in edges:
            c += path(2 * s[e], mask >> e[0] & 1, mask >> e[1] & 1)
        best = min(best, c)
    return best


def random_deg3(nv, m):
    deg = [0] * nv; E = []
    cand = list(itertools.combinations(range(nv), 2)); R.shuffle(cand)
    for a, b in cand:
        if len(E) < m and deg[a] < 3 and deg[b] < 3:
            E.append((a, b)); deg[a] += 1; deg[b] += 1
    return E


# ---------- Part 2 ----------
def shapley_weight(t, l):
    return F(1, (l + 1) * comb(l, t))      # t!(l-t)!/(l+1)!  with l = n-2


def build(l, k, Y, b):
    """Coalitions are bitmasks: bits 0..l-1 ground set, bit l = i, bit l+1 = j."""
    w = shapley_weight(k, l)
    assert w == shapley_weight(k + 1, l)
    I, J = 1 << l, 1 << (l + 1)
    Yset = set(Y)
    Z = {a | c for a, c in itertools.combinations(Y, 2) if bin(a & c).count("1") == k - 1}
    rho = F(l - k, l + 1) + (F(b) - F(1, 2)) * w
    x, free = {}, []
    for T in range(1 << l):
        t = bin(T).count("1")
        x[T] = F(0); x[T | J] = rho; x[T | I | J] = 1 + rho
        x[T | I] = F(1) if (t > k or T in Yset) else F(0)
        if T in Yset or T in Z:
            free.append(T | I)
    return x, free, Z, w


def functional(v, l):
    I, J = 1 << l, 1 << (l + 1)
    return sum(shapley_weight(bin(T).count("1"), l) * (v[T | I] - v[T | J]) for T in range(1 << l))


def shapley_direct(v, n, p):
    from math import factorial as f
    tot = F(0)
    for S in range(1 << n):
        if not S >> p & 1:
            s = bin(S).count("1")
            tot += F(f(s) * f(n - s - 1), f(n)) * (v[S | 1 << p] - v[S])
    return tot


def is_monotone(v, n):
    return all(v[S] <= v[S | 1 << p] for S in range(1 << n) for p in range(n) if not S >> p & 1)


def is_superadditive(v, n):
    full = (1 << n) - 1
    for S in range(1, 1 << n):
        c = full ^ S; T = c
        while T:
            if T > S and v[S] + v[T] > v[S | T]:
                return False
            T = (T - 1) & c
    return True


def check_game(l, k, Y, deep):
    n = l + 2; I = 1 << l; J = 1 << (l + 1)
    adj = [(a, c) for a, c in itertools.combinations(range(len(Y)), 2)
           if bin(Y[a] & Y[c]).count("1") == k - 1]
    tau = vc(len(Y), adj)
    Yi = [y | I for y in Y]
    nQ = 0
    for b in range(1, len(Y) + 1):
        x, free, Z, w = build(l, k, Y, b)
        assert is_monotone(x, n) and is_superadditive(x, n) and x[0] == 0
        base = functional(x, l)
        assert base == w * (len(Y) - b + F(1, 2)) > 0
        if deep and b == 1:
            assert base == shapley_direct(x, n, l) - shapley_direct(x, n, l + 1)
        # bounds implied by known values alone, in both classes: known subset/superset or partition
        for A in free:
            T = A ^ I
            assert x[T] + x[I] == 0                       # superadditive lower bound 0
            assert x[A | J] - x[J] == 1                    # superadditive upper bound 1
            assert max(x[S] for S in (T, I)) == 0          # monotone lower bound 0
        found = False
        for r in range(0, b + 1):
            for Q in itertools.combinations(free, r):
                Qs = set(Q)
                v = dict(x)
                for A in free:   # claimed minimiser
                    v[A] = F(int(any(D & A == D for D in Qs)))
                nQ += 1
                if deep:
                    assert is_monotone(v, n) and is_superadditive(v, n)
                else:
                    assert is_monotone(v, n)
                # each value 1 is forced by a disclosed subset (monotone), or by D plus the null
                # coalition A\D (superadditive); value 0 is the implied lower bound: v is minimal.
                for A in free:
                    if v[A] == 1:
                        D = next(D for D in Qs if D & A == D)
                        assert D == A or x[A ^ D] == 0
                if functional(v, l) > 0:
                    found = True
        assert found == (tau <= b), (l, k, Y, b, tau)
    return nQ, tau, len(adj)


def lp_check(l, k, Y, b, trials):
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    n = l + 2; x, free, Z, w = build(l, k, Y, b)
    ix = {A: p for p, A in enumerate(free)}
    r, c, d, rhs, m = [], [], [], [], 0
    full = (1 << n) - 1
    for S in range(1, 1 << n):          # all superadditivity rows that touch a free coordinate
        co = full ^ S; T = co
        while T:
            if T > S and (S in ix or T in ix or S | T in ix):
                h = F(0)
                for A, sg in ((S, 1), (T, 1), (S | T, -1)):
                    if A in ix:
                        r.append(m); c.append(ix[A]); d.append(sg)
                    else:
                        h -= sg * x[A]
                rhs.append(float(h)); m += 1
            T = (T - 1) & co
    M = coo_matrix((d, (r, c)), shape=(m, len(free)))
    I = 1 << l
    cost = np.array([float(shapley_weight(bin(A ^ I).count("1"), l) / w) for A in free])
    const = float((functional(x, l)) / w) - cost.sum()
    worst = 0.0
    for _ in range(trials):
        Q = set(R.sample(free, R.randint(0, min(b, len(free)))))
        bnd = [(1, 1) if A in Q else (None, None) for A in free]   # no boxes: bounds are implied
        res = linprog(cost, A_ub=M, b_ub=rhs, bounds=bnd, method="highs")
        assert res.status == 0
        claim = sum(cost[ix[A]] * any(D & A == D for D in Q) for A in free)
        worst = max(worst, abs(res.fun - claim))
        assert (res.fun + const > 1e-7) == (claim + const > 1e-7)
    return worst


def random_induced(l, k, size):
    allk = [sum(1 << p for p in c) for c in itertools.combinations(range(l), k)]
    R.shuffle(allk); Y = []
    near = lambda a, c: bin(a & c).count("1") == k - 1
    for y in allk:
        nb = [a for a in Y if near(a, y)]
        if len(Y) < size and (nb or not Y or R.random() < .2) and not any(near(a, c) for a, c in itertools.combinations(nb, 2)):
            Y.append(y)
    return Y


def main(out):
    t0 = time.time(); res = {"seed": 20261226, "embedding": [], "games": [], "lp": []}
    named = {
        "K2": (2, [(0, 1)]), "K3": (3, [(0, 1), (0, 2), (1, 2)]),
        "K4": (4, list(itertools.combinations(range(4), 2))),
        "K33": (6, [(a, b) for a in range(3) for b in range(3, 6)]),
        "prism": (6, [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (0, 3), (1, 4), (2, 5)]),
        "petersen": (10, [(p, (p + 1) % 5) for p in range(5)] + [(p, p + 5) for p in range(5)] + [(p + 5, (p + 2) % 5 + 5) for p in range(5)]),
    }
    for g in range(12):
        nv = R.randint(4, 11); named[f"rnd{g}"] = (nv, random_deg3(nv, R.randint(3, 16)))
    for name, (nv, E) in named.items():
        E = [tuple(sorted(e)) for e in E]
        B, pts, want, s = embed(nv, E)
        ok = induced_ok(B, pts, want)
        a, b = vc(nv, E), vc_subdivided(nv, E, s)
        res["embedding"].append(dict(graph=name, V=nv, E=len(E), n=2 * B + 5, points=len(pts), induced=ok,
                                     vc=a, vc_sub=b, shift=sum(s.values()), vc_ok=b == a + sum(s.values())))
        assert ok and b == a + sum(s.values()), name
    c5 = [0b00011, 0b00110, 0b01100, 0b11000, 0b10001]
    tests = [(5, 2, c5, True)] + [(5, 2, random_induced(5, 2, 5), True) for _ in range(8)]
    tests += [(7, 3, random_induced(7, 3, R.randint(5, 7)), False) for _ in range(6)]
    for l, k, Y, deep in tests:
        nQ, tau, m = check_game(l, k, Y, deep)
        res["games"].append(dict(n=l + 2, V=len(Y), E=m, vc=tau, sets_checked=nQ, superadditive_checked_per_set=deep))
    for l, k, Y, _ in tests[:9]:
        res["lp"].append(lp_check(l, k, Y, max(1, len(Y) // 2 + 1), 25))
    res["lp_max_abs_diff"] = max(res["lp"]); res["seconds"] = round(time.time() - t0, 1)
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({"embedding_ok": len(res["embedding"]), "games_ok": len(res["games"]),
                      "sets": sum(g["sets_checked"] for g in res["games"]), "lp_calls": 25 * len(res["lp"]),
                      "lp_max_abs_diff": res["lp_max_abs_diff"], "seconds": res["seconds"]}))


if __name__ == "__main__":
    main(sys.argv[1])
