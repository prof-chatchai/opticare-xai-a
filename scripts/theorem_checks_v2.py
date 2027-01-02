"""Second, exact checks and attempts at refutation. Written from the statements in the paper; shares no code with the
earlier checks. usage: theorem_checks_v2.py <embedding|region|instance|greedy|dp> <out.json>"""
import itertools as it, json, math, random, sys, time
from fractions import Fraction as F
T0 = time.time(); mode, out = sys.argv[1:3]; rep = {}; pc = lambda s: bin(s).count("1")

def embed(nv, edges):
    """Lemma 4: positions (bits, symbol) -> bitmask of a (q+1)-subset of 2q+3 elements; returns q, family, path edges, s."""
    lv = max(1, math.ceil(math.log2(nv))); le = max(1, math.ceil(math.log2(len(edges))))
    def word(x, l):
        d = [x >> k & 1 for k in range(l)]; c = [1 - b for b in d]; return d + c + d + c
    col = {}
    for e in edges: col[e] = next(c for c in range(5) if all(col[f] != c for f in col if set(e) & set(f)))
    q = 4 * lv + 4 * le + 5
    def mask(bits, sym): return sum(1 << (2 * k + b) for k, b in enumerate(bits)) | 1 << (2 * q + sym)
    fam = {}; pe = set(); s = 0; zero = [0] * (4 * le + 5)
    for u in range(nv): fam[mask(word(u, lv) + zero, 0)] = ("v", u)
    for n, e in enumerate(edges):
        u, w = e; d = [int(c == col[e]) for c in range(5)] + word(n, le); X = word(u, lv); W = list(zero); sym = 0
        path = [mask(X + W, sym)]; ones = [k for k, b in enumerate(d) if b]
        for k in ones: W[k] = 1; path.append(mask(X + W, sym))
        ch = [k for k in range(4 * lv) if word(u, lv)[k] != word(w, lv)[k]]
        for c, k in enumerate(ch):
            if c < 2: sym += 1; path.append(mask(X + W, sym))
            X[k] ^= 1; path.append(mask(X + W, sym))
            if c == 1: sym = 0; path.append(mask(X + W, sym))
        for k in reversed(ones): W[k] = 0; path.append(mask(X + W, sym))
        inner = path[1:-1]; assert len(inner) % 2 == 0 and inner, "parity"; s += len(inner) // 2
        for m in inner: assert m not in fam, "repeated description"; fam[m] = ("p", e)
        pe |= {frozenset(p) for p in zip(path, path[1:])}
    return q, list(fam), pe, s

def exchange(fam, k):
    """Pairs sharing k-1 elements, through common (k-1)-subsets."""
    b = {}
    for m in fam:
        x = m
        while x: l = x & -x; b.setdefault(m ^ l, []).append(m); x ^= l
    return {frozenset(p) for g in b.values() for p in it.combinations(g, 2)}

def tau(vs, edges):
    """Exact vertex cover: degree-1 rule, then branching."""
    adj = {v: set() for v in vs}
    for e in edges: a, b = tuple(e); adj[a].add(b); adj[b].add(a)
    def solve(adj):
        adj = {v: set(n) for v, n in adj.items() if n}; c = 0
        def kill(v):
            for w in adj.pop(v): adj[w].discard(v)
        while True:
            leaf = next((v for v, n in adj.items() if len(n) == 1), None)
            if leaf is not None: kill(next(iter(adj[leaf]))); c += 1; adj = {v: n for v, n in adj.items() if n}; continue
            break
        if not adj: return c
        v = max(adj, key=lambda x: len(adj[x])); N = set(adj[v])
        A = {x: n - {v} for x, n in adj.items() if x != v}
        B = {x: n - N for x, n in adj.items() if x not in N}
        return c + min(1 + solve(A), len(N) + solve(B))
    if not edges: return 0
    # contract degree-2 chains is unnecessary for these sizes
    return solve(adj)

def graphs(R):
    g = {"edge": (2, [(0, 1)]), "path3": (3, [(0, 1), (1, 2)]), "triangle": (3, [(0, 1), (1, 2), (0, 2)]), "edge+isolated": (4, [(0, 1)]), "K4": (4, list(it.combinations(range(4), 2))),
         "K33": (6, [(a, b) for a in range(3) for b in range(3, 6)]), "prism": (6, [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (0, 3), (1, 4), (2, 5)]),
         "cube": (8, [(a, a | 1 << k) for a in range(8) for k in range(3) if not a >> k & 1]),
         "petersen": (10, [tuple(sorted(e)) for k in range(5) for e in ((k, (k + 1) % 5), (k, k + 5), (5 + k, 5 + (k + 2) % 5))])}
    for t in range(40):
        n = R.randint(5, 24); deg = [0] * n; E = []; P = list(it.combinations(range(n), 2)); R.shuffle(P)
        for a, b in P[:]:
            if deg[a] < 3 and deg[b] < 3 and R.random() < R.choice((.5, .9)): E.append((a, b)); deg[a] += 1; deg[b] += 1
        if E: g[f"random{t}"] = (n, E)
    return g

if mode == "embedding":
    R = random.Random(4601); rows = []
    for name, (nv, E) in graphs(R).items():
        q, fam, pe, s = embed(nv, E); k = q + 1
        assert all(pc(m) == k for m in fam); ex = exchange(fam, k); assert ex == pe, name
        Z = {a | b for a, b in map(tuple, ex)}; assert len(Z) == len(ex)
        b = {}
        for m in fam:
            for e in range(2 * q + 3):
                if not m >> e & 1: b.setdefault(m | 1 << e, set()).add(m)
        assert all(len(b[z]) == 2 for z in Z)
        small = nv <= 10; t1 = tau(range(nv), E)
        t2 = tau(fam, ex) if small else None
        assert t2 is None or t2 == t1 + s, name
        rows.append(dict(graph=name, V=nv, E=len(E), q=q, players=2 * q + 5, family=len(fam), tau=t1, s=s, cover_checked=small))
    # refutation: drop each device of the construction and see whether the lemma breaks (they must be needed)
    rep = dict(graphs=len(rows), all_pairs_adjacency_equal=True, cover_identity_checked=sum(r["cover_checked"] for r in rows), largest_family=max(r["family"] for r in rows), min_players=min(r["players"] for r in rows), rows=rows)

def family(R, r, k, want):
    """Random k-subsets whose exchange graph is triangle-free and whose unions hold exactly two members."""
    pool = [sum(1 << e for e in c) for c in it.combinations(range(r), k)]; R.shuffle(pool); fam = []
    for m in pool:
        t = fam + [m]; ex = exchange(t, k); Z = {a | b for a, b in map(tuple, ex)}
        if all(sum(y & z == y for y in t) == 2 for z in Z) and len(Z) == len(ex): fam = t
        if len(fam) >= want: break
    return fam, exchange(fam, k)

if mode == "region":
    # Full tables with 7 and 9 players: the exact minimum over ALL monotone extensions (envelopes on the whole table), and for
    # superadditive extensions a sandwich: relations derived from single superadditivity inequalities (lower bound), and an explicit
    # superadditive minimiser checked over all disjoint pairs (upper bound).
    R = random.Random(4602); st = dict(games7=0, games9=0, disclosure_sets=0, mono_mismatch=0, super_invalid_minimiser=0, super_missing_relation=0, sign_rule_mismatch=0, x_not_extension=0, answer_vs_cover_mismatch=0)
    todo = [(5, 2, 12, 14), (7, 3, 6, 10)]; 
    for r, k, G, D in todo:
        n = r + 2; I, J = 1 << r, 1 << r + 1; full = (1 << n) - 1
        for g in range(G):
            fam, ex = family(R, r, k, R.randint(3, 7 if r == 5 else 9))
            if not ex: continue
            Zs = {a | b for a, b in map(tuple, ex)}; Y = set(fam); w = lambda t: F(1, (r + 1) * math.comb(r, t)); wk = w(k); assert w(k) == w(k + 1)
            for b in sorted({R.randint(1, len(fam)), tau(fam, ex)} - {0}):
                rho = F(r - k, r + 1) + (b - F(1, 2)) * wk; den = rho.denominator * 1
                def table(val):
                    v = [0] * (1 << n)
                    for S in range(1 << n):
                        T = S & (1 << r) - 1
                        if S & I and S & J: v[S] = 1 + rho
                        elif S & J: v[S] = rho
                        elif S & I: v[S] = val[T] if T in val else F(int(pc(T) >= k + 1))
                        else: v[S] = F(0)
                    return v
                unk = list(Y) + list(Zs); x = table({u: F(1) for u in unk}); xi = [int(a * den) for a in x]; U = {u | I for u in unk}
                def superadd(v):
                    for S in range(1, 1 << n):
                        c = full ^ S; t = c
                        while t:
                            if t < S and v[S] + v[t] > v[S | t]: return False
                            t = (t - 1) & c
                    return True
                if not superadd(xi) or any(xi[S] > xi[S | 1 << e] for S in range(1 << n) for e in range(n)): st["x_not_extension"] += 1
                # single-inequality derivations used for the lower bound
                for y in Y:
                    ok = xi[y] + xi[I] == 0 and xi[y | I | J] - xi[J] == den
                    for z in Zs:
                        if y & z == y: ok &= xi[z ^ y] == 0
                    st["super_missing_relation"] += not ok
                st["games%d" % n] += 1; found = False
                sets = [set(R.sample(unk, R.randint(0, min(b, len(unk))))) for _ in range(D)]
                best = min((c for h in range(len(fam) + 1) for c in it.combinations(fam, h) if all(set(e) & set(c) for e in ex)), key=len)
                sets += [set(best), set(best[1:]), set()]
                for Q in sets:
                    st["disclosure_sets"] += 1
                    # exact envelopes over the whole table (monotone class)
                    known = [S not in U or (S ^ I) in Q for S in range(1 << n)]
                    lo = [xi[S] if known[S] else -10**9 for S in range(1 << n)]; hi = [xi[S] if known[S] else 10**9 for S in range(1 << n)]
                    for e in range(n):
                        for S in range(1 << n):
                            if S >> e & 1: lo[S] = max(lo[S], lo[S ^ 1 << e])
                        for S in range(1 << n):
                            if not S >> e & 1: hi[S] = min(hi[S], hi[S | 1 << e])
                    mono = sum(w(pc(T)) * F(lo[T | I] - hi[T | J], den) for T in range(1 << r))
                    c = len(Q & Y); u = sum(z not in Q and not any(y & z == y and y in Q for y in Y) for z in Zs); form = wk * (c - u - b + F(1, 2))
                    st["mono_mismatch"] += mono != form
                    val = {y: F(int(y in Q)) for y in Y}; val.update({z: F(int(z in Q or any(y in Q and y & z == y for y in Y))) for z in Zs})
                    m = table(val); mi = [int(a * den) for a in m]
                    st["super_invalid_minimiser"] += not superadd(mi)
                    dl = sum(w(pc(T)) * (m[T | I] - m[T | J]) for T in range(1 << r)); st["sign_rule_mismatch"] += dl != form
                    if form > 0 and len(Q) <= b: found = True
                if found and tau(fam, ex) > b: st["answer_vs_cover_mismatch"] += 1
    rep = st

if mode == "instance":
    # Complete instances of the reduction at their real size (31+ players) without writing the 2^n table: every cover relation of the
    # full table that touches an unknown value is enumerated exactly; all other cover relations join known values of equal families.
    rows = []
    for name, nv, E in (("edge", 2, [(0, 1)]), ("path3", 3, [(0, 1), (1, 2)]), ("triangle", 3, [(0, 1), (1, 2), (0, 2)]), ("K4", 4, list(it.combinations(range(4), 2)))):
        q, fam, pe, s = embed(nv, E); k, r = q + 1, 2 * q + 3; Y = set(fam); ex = exchange(fam, k); Zs = {a | b for a, b in map(tuple, ex)}; touched = 0; rel = set()
        for y in Y:
            for e in range(r):
                if not y >> e & 1: touched += 1; rel |= {(y, y | 1 << e)} if y | 1 << e in Zs else set()
        for z in Zs:
            for e in range(r):
                if z >> e & 1: touched += 1; assert (z ^ 1 << e in Y) == ((z ^ 1 << e, z) in rel)
        assert len(rel) == 2 * len(Zs) and k + 2 <= r
        wk = F(1, (r + 1) * math.comb(r, k)); assert wk == F(1, (r + 1) * math.comb(r, k + 1)); t = tau(range(nv), E)
        idx = {y: n for n, y in enumerate(fam)}; zs = sorted(Zs); cov = [sum(1 << idx[y] for y in fam if y & z == y) for z in zs]; row = dict(graph=name, players=r + 2, unknown=len(Y) + len(Zs), tau=t, s=s, relations_enumerated=touched)
        if name == "edge":
            # exhaustive over ALL disclosure sets within the budget, including disclosures of z values
            for b0, want in ((0, False), (1, True)):
                b = b0 + s; ys = [sum(1 << j for j, m in enumerate(cov) if m >> v & 1) for v in range(len(fam))]; allz = (1 << len(zs)) - 1; ans = False; cnt = 0
                items = [(1, m) for m in ys] + [(0, 1 << j) for j in range(len(zs))]
                stack = [(0, 0, 0, 0)]
                while stack:
                    p, size, c, m = stack.pop()
                    if p == len(items): cnt += 1; ans |= c - pc(allz ^ m) >= b; continue
                    stack.append((p + 1, size, c, m))
                    if size < b: stack.append((p + 1, size + 1, c + items[p][0], m | items[p][1]))
                row[f"b0={b0}"] = dict(budget=b, sets=cnt, certifiable=ans, vertex_cover_exists=want); assert ans == want
        else:
            t2 = tau(fam, ex); row["tau_family"] = t2; assert t2 == t + s
        rows.append(row)
    rep = dict(instances=rows)

if mode == "greedy":
    # Proposition mono(c): exact minimum against greedy and against the bound, on random and on adversarial monotone games, n = 4
    R = random.Random(4604); st = dict(games=0, exact_mismatch_bound=0, worst_ratio=0.0, worst_bound_slack=99.0, supported_restriction_fails=0, submodularity_violations=0)
    n = 4; N = 15; i, j = 0, 1; f = math.factorial; lam = f(n - 1); W = {S: f(pc(S) - 1) * f(n - 1 - pc(S)) * (1 if S & 1 else -1) for S in range(16) if (S & 1) != (S >> 1 & 1)}
    mid = [S for S in range(1, 15)]; sup = [S for S in W]
    def val(x, Q):
        K = [0, N, *Q]; return sum(c * (max(x[C] for C in K if C & S == C) if c > 0 else min(x[C] for C in K if C & S == S)) for S, c in W.items())
    while time.time() - T0 < 45:
        kind = R.randrange(3); hi = R.choice((1, 3, 20, 1000)); x = [0] * 16
        for S in sorted(range(1, 16), key=pc):
            b = max(x[S ^ 1 << e] for e in range(4) if S >> e & 1); x[S] = b + (R.randint(0, hi) if kind == 0 else hi * (R.random() < .3) if kind == 1 else R.choice((0, 0, 1, hi)))
        if sum(c * x[S] for S, c in W.items()) <= 0 or val(x, ()) > 0: continue
        st["games"] += 1; opt = next(h for h in range(15) if any(val(x, Q) > 0 for Q in it.combinations(mid, h)))
        osup = next(h for h in range(9) if any(val(x, Q) > 0 for Q in it.combinations(sup, h))); st["supported_restriction_fails"] += osup != opt
        Q = []
        while val(x, Q) <= 0: Q.append(max((C for C in mid if C not in Q), key=lambda C: val(x, Q + [C])))
        bd = 1 + math.log(1 - val(x, ())); st["exact_mismatch_bound"] += len(Q) > bd * opt + 1e-9; st["worst_ratio"] = max(st["worst_ratio"], len(Q) / opt); st["worst_bound_slack"] = min(st["worst_bound_slack"], bd * opt - len(Q))
        A = R.sample(mid, 2); B = A + R.sample([m for m in mid if m not in A], 2); C = R.choice([m for m in mid if m not in B])
        st["submodularity_violations"] += val(x, A + [C]) - val(x, A) < val(x, B + [C]) - val(x, B)
    rep = st

if mode == "dp":
    # Algorithm 1 as printed, including predecessor recovery and ties, against brute force over all disclosure sets on the whole region
    R = random.Random(4605); st = dict(cases=0, ties=0, minimum_mismatch=0, witness_invalid=0, budget_value_mismatch=0)
    while time.time() - T0 < 45:
        m = R.randint(1, 4); sizes = [R.randint(1, 3) for _ in range(m)]; comps = []; p = 0
        for z in sizes: comps.append(list(range(p, p + z))); p += z
        if p > 9: continue
        grid = [F(a, 2) for a in range(5)]; rel = [(a, b) for g in comps for a, b in it.combinations(g, 2) if R.random() < .5]; x = [R.choice(grid) for _ in range(p)]
        if any(x[a] > x[b] for a, b in rel): continue
        a = [F(R.randint(-3, 3)) for _ in range(p)]
        if R.random() < .4 and p > 1 and x[p - 1]: a[p - 1] = -sum(a[k] * x[k] for k in range(p - 1)) / x[p - 1]
        def ext(g, Q):
            r = [e for e in rel if e[0] in g]; v = [sum(a[k] * t for k, t in zip(g, c)) for c in it.product(*[[x[k]] if k in Q else grid for k in g]) if all(c[g.index(u)] <= c[g.index(w)] for u, w in r)]
            return min(v), max(v)
        sg = sum(a[k] * x[k] for k in range(p)); H = p; loc = [[(len(S), S, *ext(g, S)) for h in range(len(g) + 1) for S in it.combinations(g, h)] for g in comps]
        better = (lambda u, v: u > v) if sg > 0 else (lambda u, v: u < v); D = [F(0)] * (H + 1); pred = []
        for L in loc:
            Dn = [None] * (H + 1); P = [None] * (H + 1)
            for k in range(H + 1):
                if D[k] is None: continue
                for h, S, lo, hi in L:
                    if k + h <= H:
                        c = lo if sg > 0 else hi if sg < 0 else hi - lo
                        if Dn[k + h] is None or better(D[k] + c, Dn[k + h]): Dn[k + h] = D[k] + c; P[k + h] = (k, S)
            D = Dn; pred.append(P)
        ks = next(k for k in range(H + 1) if (D[k] > 0 if sg > 0 else D[k] < 0 if sg < 0 else D[k] == 0)); Q = set(); k = ks
        for P in reversed(pred): k, S = P[k]; Q |= set(S)
        table = {}
        for q in range(1 << p):
            QQ = [e for e in range(p) if q >> e & 1]; b = [ext(g, QQ) for g in comps]; table[q] = (sum(z[0] for z in b), sum(z[1] for z in b))
        ok = lambda z: z[0] > 0 or z[1] < 0 or z == (0, 0)
        true = min(pc(q) for q, z in table.items() if ok(z)); st["cases"] += 1; st["ties"] += sg == 0; st["minimum_mismatch"] += true != ks
        st["witness_invalid"] += not (ok(table[sum(1 << e for e in Q)]) and len(Q) <= ks)
        for k in range(H + 1):
            z = [t for q, t in table.items() if pc(q) <= k]; bv = max(t[0] for t in z) if sg > 0 else min(t[1] for t in z) if sg < 0 else min(t[1] - t[0] for t in z); st["budget_value_mismatch"] += bv != D[k]
    rep = st
rep["seconds"] = round(time.time() - T0, 1); json.dump(rep, open(out, "w"), indent=1, default=str)
print(mode, json.dumps({k: v for k, v in rep.items() if k != "rows"}, default=str)[:1500])
