# WP2: exploratory games from public nurse-rostering instances

Scripts: `scripts/wp2_nrp_games.py`, `scripts/wp2_nrp_disclosure.py`, `scripts/wp2_bootstrap.py` (manuscript section "Exploratory games from public nurse-rostering instances").

Instance files are **not** included: no licence statement was found. Download `instances1_24.zip` from https://schedulingbenchmarks.org/nrp/ (the instance site cites Burke and Curtois, EJOR 237(1), 2014, doi:10.1016/j.ejor.2014.01.039; see also Brucker et al., J. Heuristics 16(4), 2010, doi:10.1007/s10732-008-9099-6). Archive used: SHA-256 `43e0036d9111e352cfbc42d0f351a5a150e3d467b5366cc4176e9726515d01a7`.

```
python -I scripts/wp2_nrp_games.py <instances dir> games.json 1 2 3 4 5 6 7 10 11 12 18   # NRP_TL=120 (s per MILP, HiGHS via scipy)
python scripts/wp2_nrp_disclosure.py games.json > disclosure.log
python scripts/wp2_bootstrap.py disclosure.log
python scripts/make_tab_nrp.py disclosure.log tab_nrp.tex   # per-instance table (manuscript Table tab:nrp)
```
Expected (manuscript): 66 comparisons, 0 ties, 316 -> 257 disclosures (-18.7%), per instance 16.7-22.6%, bootstrap 17.5-20.0%. Instances with any coalition infeasible or not solved within the time limit are skipped. Solve times depend on the machine; a coalition hitting the limit on a slower machine drops that instance.
