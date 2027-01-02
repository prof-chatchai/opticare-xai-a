import itertools, json, pathlib, random, sys
import pytest
B = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(B / "scripts"))
from nrp_followup import SUB, bounds, ok, weights
def test_weights_sum():
    for n in (3, 4, 5):
        P, M = weights(n, 0, 1); f = __import__("math").factorial(n - 1); assert sum(P.values()) == sum(M.values()) == f
def test_closed_form_is_attained():
    R = random.Random(3)
    for _ in range(100):
        it = [(R.randint(1, 9), R.randrange(16)) for _ in range(5)]; v = [sum(c for c, m in it if m & S) for S in range(16)]
        Q = R.sample(range(1, 15), 4); K = [0, 15, *Q]; P, M = weights(4, 0, 1)
        dn = [max(v[C] for C in K if C & S == C) for S in range(16)]; up = [min(v[C] for C in K if C & S == S) for S in range(16)]
        u = [up[S] if S >> 1 & 1 else dn[S] for S in range(16)]
        assert all(u[C] == v[C] for C in K) and all(u[S] <= u[S | 1 << k] for S in range(16) for k in range(4))
        assert sum(w * u[S] for S, w in P.items()) - sum(w * u[S] for S, w in M.items()) == bounds(P, M, v, v[0], v[15], Q, SUB)[0]
@pytest.mark.skipif(not (B / 'data/nrp/nrp_v2_merged.json').exists(), reason='data/nrp is not distributed')
def test_ties_need_six():
    v = {int(k): round(x[0]) for k, x in json.load(open(B / "data/nrp/nrp_v2_merged.json"))["11"].items()}; P, M = weights(4, 0, 3)
    c = lambda r: any(ok(*bounds(P, M, v, v[0], v[15], Q, SUB), 0) for Q in itertools.combinations(range(1, 15), r)); assert c(6) and not c(5)
