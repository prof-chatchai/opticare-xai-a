"""Distinct disclosure sets and graphs behind monotone_hardness_check.py (same random stream). usage: count_distinct.py <mono.json> <out.json>"""
import itertools, json, math, os, sys, tempfile
import networkx as nx
import monotone_hardness_check as m
G = []
def rec(l, k, Y, deep):
    E = [(a, c) for a, c in itertools.combinations(range(len(Y)), 2) if bin(Y[a] & Y[c]).count("1") == k - 1]
    g = nx.Graph(E); g.add_nodes_from(range(len(Y))); free = len(Y) + len({Y[a] | Y[c] for a, c in E}); G.append((l + 2, len(Y), len(E), free, g))
    return sum(math.comb(free, r) for b in range(1, len(Y) + 1) for r in range(b + 1)), 0, len(E)
m.check_game = rec; m.lp_check = lambda *a: 0.0
f = os.path.join(tempfile.gettempdir(), "cd.json"); m.main(f)
s = json.load(open(sys.argv[1]))["games"]
assert [(a[0], a[1], a[2]) for a in G] == [(x["n"], x["V"], x["E"]) for x in s] and [x["sets_checked"] for x in json.load(open(f))["games"]] == [x["sets_checked"] for x in s]
iso = {}
for n in (7, 9):
    c = []
    for a in G:
        if a[0] == n and not any(nx.is_isomorphic(a[4], h) for h in c): c.append(a[4])
    iso[n] = len(c)
r = dict(checks=sum(x["sets_checked"] for x in s), distinct=sum(math.comb(a[3], q) for a in G for q in range(a[1] + 1)), graphs_up_to_isomorphism=iso)
json.dump(r, open(sys.argv[2], "w")); print(r)
