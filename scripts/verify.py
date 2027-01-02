"""Compare recomputed results with results/expected and check the numbers quoted in the manuscript.
usage: python scripts/verify.py [path to main.tex]   writes evidence/claims.csv"""
import csv, json, pathlib, re, sys
B = pathlib.Path(__file__).resolve().parents[1]; O = B / "results"; X = O / "expected"
L = lambda p: json.load(open(p, encoding="utf8"))
def strip(x):      # drop timings and versions
    if isinstance(x, dict): return {k: strip(v) for k, v in x.items() if k not in ("scipy", "seconds", "t_milp", "t_greedy", "mean_check_ms", "mean_solve_ms")}
    return [strip(v) for v in x] if isinstance(x, list) else x
fail = 0
for f in ("nrp_followup", "lattice_all", "scale_monotone", "mono_R35", *(f"exact_{m}" for m in ("reductions", "dp", "box", "monotone")), *(f"prospective_{n}" for n in (4, 5, 6, 7)), *(f"theorem_{m}" for m in ("embedding", "region", "instance"))):
    if (O / f"{f}.json").exists():
        ok = strip(L(O / f"{f}.json")) == strip(L(X / f"{f}.json")); fail += not ok; print("MATCH" if ok else "DIFFERS", f)
    else: print("NOT RUN", f)
N, A, K, S, M = L(X / "nrp_followup.json"), L(X / "lattice_all.json"), L(X / "r35_checks.json"), L(X / "scale_monotone.json")["rows"], L(X / "mono_distinct.json")
T = lambda t, s, k: N[t]["totals"][s][k]
pct = lambda a, b: "%.1f" % (100 * (1 - a / b))
C = []
def claim(i, text, value, src, code, where): C.append((i, text, str(value), src, code, where))
for t in "AB":
    b, m, l, p = T(t, "independent", "minimum"), T(t, "matching", "minimum"), A[t]["all"], 2 * N[t]["pairs"]
    claim(f"NRP-{t}-1", "minimum box/matching/lattice", f"{b}, {m}" if t == "B" else f"{b} to {m}", "lattice_all.json;nrp_followup.json", "lattice_all_coalitions.py", "Table 6, Fig. 2")
    claim(f"NRP-{t}-2", "lattice minimum over all coalitions", l, "lattice_all.json", "lattice_all_coalitions.py", "Table 6")
    claim(f"NRP-{t}-3", "charged saving, matching", pct(m + p, b + p) + r"\%", "nrp_followup.json", "build_artifacts.py", "Table 6")
    claim(f"NRP-{t}-4", "charged saving, lattice", pct(l + p, b + p) + r"\%", "lattice_all.json", "build_artifacts.py", "Table 6")
    jb, jm, jl = T(t, "independent", "joint"), T(t, "matching", "joint"), A[t]["joint"]
    claim(f"NRP-{t}-5", "joint minima", f"{jb}, {jm} and {jl}", "lattice_all.json", "joint_recheck.py", "Table 6, B2")
    claim(f"NRP-{t}-6", "joint saving, matching", pct(jm, jb) + r"\%", "lattice_all.json", "joint_recheck.py", "text")
    claim(f"NRP-{t}-7", "joint saving, lattice", pct(jl, jb) + r"\%", "lattice_all.json", "joint_recheck.py", "text")
    claim(f"NRP-{t}-8", "online greedy", "%d, %d and %d" % tuple(T(t, s, "online") for s in ("independent", "matching", "lattice")), "nrp_followup.json", "nrp_followup.py", "Table 6")
claim("NRP-B-9", "lattice total, supported coordinates only", f"{A['B']['supported']} instead of {A['B']['all']}", "lattice_all.json", "lattice_all_coalitions.py", "text")
claim("NRP-M-1", "matching along the other stressor", f"{K['A']['matching']['second']} in Set A and {K['B']['matching']['second']} in Set B", "r35_checks.json", "r35_checks.py", "text")
claim("NRP-M-2", "best matching", f"{K['A']['matching']['best']} and {K['B']['matching']['best']}", "r35_checks.json", "r35_checks.py", "text")
claim("NRP-M-3", "worst matching", f"{K['A']['matching']['worst']} and {K['B']['matching']['worst']}", "r35_checks.json", "r35_checks.py", "text")
w = A["A_weights_div10"]; claim("NRP-S-1", "weights divided by ten", f"and {w['all']} disclosures", "lattice_all.json", "lattice_all_coalitions.py", "text")
claim("NRP-I-1", "intermediate design, lattice", f"and {A['intermediate']['all']}.", "lattice_all.json", "lattice_all_coalitions.py", "text")
claim("SCALE-1", "greedy optimal", f"optimal in {sum(r['greedy'] == r['milp'] for r in S)} games", "scale_monotone.json", "nrp_followup.py", "Table 7")
claim("THM-1", "distinct family-set pairs", f"{M['distinct'] // 1000}{{,}}{M['distinct'] % 1000}", "mono_distinct.json", "count_distinct.py", "text")
claim("THM-2", "disclosure-set checks", f"{M['checks'] // 1000}{{,}}{M['checks'] % 1000}", "mono_R35.json", "monotone_hardness_check.py", "text")
P = [L(X / f"prospective_{n}.json")["summary"] for n in (4, 5, 6, 7)]
def total(ev, f): return sum(v[f] for s in P for k, v in s.items() if f" {ev} width " in k)
assert total("valid", "incorrect") == 0
num = lambda x: f"{x // 1000}{{,}}{x % 1000:03d}"
claim("PRO-1", "comparisons with valid relations", f"all {num(total('valid', 'comparisons'))} comparisons", "prospective_4..7.json", "prospective_study.py", "Section 6.7")
claim("PRO-2", "comparisons under wrong relations", f"{num(total('wrong', 'comparisons'))} comparisons", "prospective_4..7.json", "prospective_study.py", "Section 6.7")
claim("PRO-3", "contradictions detected", f"In {num(total('wrong', 'contradictions'))} of them", "prospective_4..7.json", "prospective_study.py", "Section 6.7")
claim("PRO-4", "certificates under wrong relations", f"It issued {total('wrong', 'certified')} certificates, a coverage of 22\\%, and {total('wrong', 'incorrect')} of these (26\\%) gave", "prospective_4..7.json", "prospective_study.py", "Section 6.7")
q = lambda i, p: "%.1f" % P[i][f"closing valid {p} strict"]["mean_runs"]
claim("PRO-5", "mean runs, width rule", f"{q(0, 'width')} runs with four players and {q(3, 'width')} with seven", "prospective_4,7.json", "prospective_study.py", "Section 6.7")
claim("PRO-6", "mean runs, random order", f"{q(0, 'random')} and {q(3, 'random')}", "prospective_4,7.json", "prospective_study.py", "Section 6.7")
V = L(X / "resolve_comparison.json"); eq = lambda *t: sum(r["equal"] for s in t for r in V[s].values() if isinstance(r, dict))
claim("SOLVE-1", "re-solved values, both sets", f"all {eq('A', 'B')} values agreed", "resolve_comparison.json", "nrp_recheck.py;compare_resolve.py", "Section 6.5")
claim("SOLVE-2", "re-solved values, sensitivity", f"all {eq('sens10', 'local1')} values agreed", "resolve_comparison.json", "nrp_recheck_sens.py;compare_resolve.py", "Section 6.5")
U = L(X / "archived_input_audit.json")["archived_inputs"]; assert U["comparisons"] == 90 and not any(U[k] for k in ("out_of_box", "overlapping_edges", "reversed_box", "interval_mismatch", "stored_certificate_rejected", "minimum_mismatch", "incorrect_sign"))
claim("ARCH-1", "archived certificates confirmed", f"all {2 * U['comparisons']} archived certificates", "archived_input_audit.json", "audit_archived_inputs.py", "Code availability")
lp = {t: L(X / f"lp_bounds_{t}.json") for t in "AB"}; assert not any(v["invalid_bounds"] for v in lp.values())
claim("LP-1", "box with relaxation bounds", f"{lp['A']['totals']['box+LP']} disclosures in Set A and {lp['B']['totals']['box+LP']} in Set B", "lp_bounds_A,B.json", "lp_bounds.py", "Section 6.5")
claim("LP-2", "lattice with relaxation bounds", f"both together need {lp['A']['totals']['lattice+LP']} and {lp['B']['totals']['lattice+LP']}", "lp_bounds_A,B.json", "lp_bounds.py", "Section 6.5")
G = L(X / "theorem_region.json"); I = L(X / "theorem_instance.json")["instances"][0]; Q = L(X / "policy_fairness.json"); D = L(X / "solver_144_reconciliation.json")["crosstab"]
claim("THM-3", "full-table disclosure sets", f"all {G['disclosure_sets']} disclosure sets tried", "theorem_region.json", "theorem_checks_v2.py", "Section 4.2")
claim("THM-4", "complete smallest instance", f"all 1{{,}}{I['b0=1']['sets'] - 10**6 :,} disclosure sets within the budget $b=7$".replace(",", "{,}").replace("{{,}}", "{,}"), "theorem_instance.json", "theorem_checks_v2.py", "Section 4.2")
claim("FAIR-1", "random order over the pool of the greedy rule", f"would need {round(Q['totals_independent_coupled']['random_same_pool_as_greedy'][1])} disclosures", "policy_fairness.json", "policy_fairness.py", "Section 6.4")
assert (D["wrapper wrong / matrix wrong"], D["wrapper refused / matrix wrong"], D["wrapper match / matrix infeasible"]) == (12, 5, 43)
claim("SOLVE-3", "wrapper and matrix counts reconciled", "the 17 wrong matrix results are these 12 and 5, and the 43 scenarios", "solver_144_reconciliation.json", "solver_audit/", "Appendix C")
P = B / "evidence" / "claims.csv"  # without main.tex the last recorded text check is kept for unchanged values
seen = {(r["claim_id"], r["value"]): r["in_text"] for r in csv.DictReader(open(P, encoding="utf8"))} if P.exists() else {}
tex = pathlib.Path(sys.argv[1]).read_text(encoding="utf8") if len(sys.argv) > 1 else None
with open(P, "w", newline="", encoding="utf8") as f:
    W = csv.writer(f, lineterminator="\n"); W.writerow("claim_id claim value result_file code manuscript_location in_text".split())
    for c in C:
        st = seen.get((c[0], c[2]), "") if tex is None else "YES" if c[2] in tex else "NO"; fail += st == "NO"; W.writerow([*c, st])
        if st == "NO": print("NOT FOUND IN TEXT", c)
print("claims", len(C), "failures", fail); sys.exit(bool(fail))
