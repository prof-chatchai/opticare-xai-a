"""Build the per-instance nurse-rostering table (manuscript Table "tab:nrp") from a disclosure log.

Usage: python scripts/make_tab_nrp.py disclosure.log [tab_nrp.tex]

Each log row written by wp2_nrp_disclosure.py is a tuple
(instance, i, j, sign, independent, coupled). The script sums the per-pair
minimum disclosures per instance and stops if the totals differ from the
manuscript (66 comparisons, 316 independent, 257 coupled).
"""
import ast
import collections
import pathlib
import sys

EXPECTED = (66, 316, 257)


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    log = pathlib.Path(argv[1])
    out_path = pathlib.Path(argv[2]) if len(argv) > 2 else pathlib.Path("tab_nrp.tex")

    rows = []
    for line in log.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("(") and line.endswith(")"):
            t = ast.literal_eval(line)
            if len(t) == 6:
                rows.append(t)

    agg = collections.OrderedDict()
    for inst, _, _, _, ind, cpl in sorted(rows, key=lambda r: int(r[0])):
        a = agg.setdefault(inst, [0, 0, 0, 0])
        a[0] += 1
        a[1] += ind
        a[2] += cpl
        a[3] += int(cpl < ind)

    tot = [sum(a[k] for a in agg.values()) for k in range(4)]
    if tuple(tot[:3]) != EXPECTED:
        sys.exit(f"totals {tot[:3]} differ from the manuscript {EXPECTED}")

    out = [r"\begin{table}[t]",
           r"\caption{Nurse-rostering games: summed per-pair minimum disclosures by instance (6 comparisons each). Source: \texttt{wp2\_nrp\_disclosure\_all\_v2.log}.}\label{tab:nrp}",
           r"\small", r"\begin{tabular}{@{}rrrrrr@{}}", r"\toprule",
           r"Instance & Pairs & Independent & Coupled & Improved & Reduction (\%) \\", r"\midrule"]
    for inst, (n, i, c, imp) in agg.items():
        out.append(f"{inst} & {n} & {i} & {c} & {imp} & {100 * (i - c) / i:.1f} \\\\")
    out += [r"\midrule",
            f"All & {tot[0]} & {tot[1]} & {tot[2]} & {tot[3]} & {100 * (tot[1] - tot[2]) / tot[1]:.1f} \\\\",
            r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    out_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{out_path}: {len(agg)} instances, totals {tot}")


if __name__ == "__main__":
    main(sys.argv)
