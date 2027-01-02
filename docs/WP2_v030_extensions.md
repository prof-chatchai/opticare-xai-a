# v0.3.0 additions: proven-optimal games, a second counting code, a second stressor set

These scripts support the revised manuscript (nurse-rostering section, Table 7, and Theorem 1). Instance files are **not** included; see `WP2_nurse_rostering.md` for the download and its SHA-256. All solver scripts parse the instance files as text only.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/nrp_games_gap0.py` | Stressor Set A, solved with a zero relative gap; stores `[value, status, dual bound, gap]` per coalition |
| `scripts/nrp_games_gap0_sens.py` | Set A with cover weights divided by `COVER_DIV` (sensitivity) |
| `scripts/nrp_games_v2.py` | Stressor Set B: extra demand on day 1 only, charged against the raised requirement while over-cover is measured against the original one (monotone by construction); minutes cut for the first `MIN_STAFF` employees |
| `scripts/nrp_disclosure_lp_check.py` | Second counting code: extrema by linear programming over the whole region; independent box, matching nesting and the full nesting lattice; handles exact ties |
| `scripts/wp4_vc_reduction.py` | Exhaustive check of the vertex-cover reduction of Theorem 1 on 60 random graphs |
| `scripts/doi_check.py` | Checks every DOI of a BibTeX file against Crossref and DataCite |

## Commands and expected results

```
# Set A, zero gap (instances 1-7, 10, 11, 12, 18); one JSON per instance
NRP_TL=900 python -I scripts/nrp_games_gap0.py <instances dir> setA/inst1.json 1
# Set B (instances 1-7, 11, 12, 18)
NRP_TL=900 DEMAND_DAYS=1 MIN_CUT=480 MIN_STAFF=2 python -I scripts/nrp_games_v2.py <instances dir> setB/inst1.json 1
# Sensitivity
NRP_TL=900 COVER_DIV=10 python -I scripts/nrp_games_gap0_sens.py <instances dir> sens/inst1.json 1
# Counting (games can be split into disjoint subsets and run in parallel)
python -I scripts/nrp_disclosure_lp_check.py setA out_setA.json [game ids...]
python -I scripts/wp4_vc_reduction.py
```

| Run | Independent | Matching | Lattice | Notes |
|---|---|---|---|---|
| Set A (66 comparisons, no ties) | 316 | 257 (-18.7%) | 200 (-36.7%) | all 176 values proven optimal; same values as the default-gap run |
| Set A, cover weights / 10 | 317 | 258 (-18.6%) | 200 (-36.9%) | no sign changes; 2 comparisons change counts |
| Set B (60 comparisons, 2 ties) | 319 | 239 (-25.1%) | 202 (-36.7%) | 160 values proven optimal; 202 allows supported coalitions only, the minimum over all coalitions is 198 (`results/expected/lattice_all.json`) |
| Theorem 1 reduction | | | | 60 graphs, 0 mismatches |

The independent and matching counts agree with `scripts/wp2_nrp_disclosure.py` (vertex enumeration) on every comparison of Set A and Set B.

## Caveats

- In Set A, the extra-demand stressor can lower an over-cover penalty, so its nesting is checked numerically, not proved. A probe that limited it to day 1 without the Set B charging rule broke nesting in instance 18; that probe is not used.
- Set B's parameters were tuned on instance 1 only. In instance 10, the Set B solver process stopped twice without output, so that instance is excluded.
- Solve times depend on the machine.
- All bounds are hindsight bounds, the games have four players, and no comparison exercises refusal.
