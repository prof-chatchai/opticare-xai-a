"""Re-solve the sensitivity (cover weights /10) and intermediate (extra demand on day 0) games with an unaffected solver."""
import subprocess,sys,os,concurrent.futures as cf
s,inp,o=sys.argv[1:4]; ids=os.environ.get('INST','1,2,3,4,5,6,7,11,18').split(',')
def run(j):
    t,g=j; out=f'{o}/{t}/inst{g}.json'; os.makedirs(f'{o}/{t}',exist_ok=True)
    if os.path.exists(out) and os.path.getsize(out): return j,'cached'
    env=dict(os.environ,NRP_TL='900',OMP_NUM_THREADS='1',**({'COVER_DIV':'10'} if t=='sens10' else {'DEMAND_DAYS':'1'}))
    f='nrp_games_gap0_sens.py' if t=='sens10' else 'nrp_games_local.py'
    with open(f'{o}/{t}/inst{g}.log','w') as l: r=subprocess.run([sys.executable,'-I',f'{s}/{f}',inp,out,g],stdout=l,stderr=l,env=env,creationflags=0x40)
    return j,r.returncode
with cf.ThreadPoolExecutor(int(os.environ.get('W','2'))) as ex:
    for r in ex.map(run,[(t,g) for g in ids for t in('local1','sens10')]): print(r,flush=True)
