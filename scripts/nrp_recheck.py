import subprocess,sys,os,concurrent.futures as cf
s,inp,o=sys.argv[1:4]
# settings of the original runs (run_nrp_gap0.sh, run_nrp_v2.sh)
os.environ.update(NRP_TL='900',OMP_NUM_THREADS='1',DEMAND_DAYS='1',MIN_CUT='480',MIN_STAFF='2')
jobs=[(t,g) for g in os.environ.get('INST','1,2,3,4,5,6,7,11,18').split(',') for t in 'AB']
def run(j):
    t,g=j; out=f'{o}/{t}/inst{g}.json'
    if os.path.exists(out) and os.path.getsize(out): return j,'cached'
    f='nrp_games_gap0.py' if t=='A' else 'nrp_games_v2.py'
    with open(f'{o}/{t}/inst{g}.log','w') as l: r=subprocess.run([sys.executable,'-I',f'{s}/{f}',inp,out,g],stdout=l,stderr=l,creationflags=0x40)
    return j,r.returncode
with cf.ThreadPoolExecutor(int(os.environ.get('W','2'))) as ex:
    for r in ex.map(run,jobs): print(r,flush=True)
