"""WP2 (v0.3.0 stressor Set B (monotone by construction): env DEMAND_DAYS=1 MIN_CUT=480 MIN_STAFF=2 reproduces the manuscript.)
 coalition-indexed games from PUBLIC nurse-rostering instances (Curtois/Qu benchmark format, schedulingbenchmarks.org/nrp).
REDUCED model (not the full benchmark model, values not comparable with published bests):
  hard: one shift/day, max shifts per type, min/max total minutes, forbidden shift successions, days off, max consecutive shifts
  soft: shift-on/off requests, cover under/over penalties.   Omitted: min consecutive shifts, min consecutive days off, max weekends.
Stressors (all restrictions or penalty-raising => v(S) <= v(S+k), a valid nesting):
  0 ABSENCE (staff 0 off days 0-2), 1 DEMAND_PLUS_ONE (+1 requirement everywhere), 2 CONSEC_MINUS_ONE (max consecutive -1), 3 MINUTES_MINUS_SHIFT (max total minutes -480).
Usage: python -I scripts/nrp_games_v2.py <instances dir> <out.json> [instance numbers...]   Input files are untrusted data: parsed as text only."""
import sys, json, itertools, pathlib, os
# v2 stressors (provably monotone): 1 = +1 demand on days < DEMAND_DAYS, charged as an extra shortfall e >= req+1-x
# with the over-cover penalty still measured against the ORIGINAL requirement, so every schedule's cost can only rise;
# 3 = maximum total minutes reduced by MIN_CUT for the first MIN_STAFF employees. Stressors 0 and 2 unchanged (feasible-set restrictions).
DEMAND_DAYS=int(os.environ.get('DEMAND_DAYS','1')); MIN_CUT=int(os.environ.get('MIN_CUT','480')); MIN_STAFF=int(os.environ.get('MIN_STAFF','1000000'))  # employees 0..MIN_STAFF-1 get the cut
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix
def parse(path):
    sec=None; d={'shifts':{},'staff':[],'off':{},'on':[],'offreq':[],'cover':[]}
    for line in pathlib.Path(path).read_text(encoding='utf-8',errors='ignore').splitlines():
        line=line.strip()
        if not line or line.startswith('#'): continue
        if line.startswith('SECTION_'): sec=line; continue
        p=line.split(',')
        if sec=='SECTION_HORIZON': d['H']=int(p[0])
        elif sec=='SECTION_SHIFTS': d['shifts'][p[0]]=(int(p[1]),[x for x in p[2].split('|') if x] if len(p)>2 else [])
        elif sec=='SECTION_STAFF':
            mx={kv.split('=')[0]:int(kv.split('=')[1]) for kv in p[1].split('|')}
            d['staff'].append(dict(id=p[0],maxshifts=mx,maxmin=int(p[2]),minmin=int(p[3]),maxcons=int(p[4])))
        elif sec=='SECTION_DAYS_OFF': d['off'].setdefault(p[0],set()).update(int(x) for x in p[1:] if x)
        elif sec=='SECTION_SHIFT_ON_REQUESTS': d['on'].append((p[0],int(p[1]),p[2],int(p[3])))
        elif sec=='SECTION_SHIFT_OFF_REQUESTS': d['offreq'].append((p[0],int(p[1]),p[2],int(p[3])))
        elif sec=='SECTION_COVER': d['cover'].append((int(p[0]),p[1],int(p[2]),int(p[3]),int(p[4])))
    return d
def solve(d,S):
    H=d['H']; sh=list(d['shifts']); ns=len(d['staff']); nsh=len(sh)
    ix=lambda e,t,s:(e*H+t)*nsh+s
    nx=ns*H*nsh; cov={(t,s):(r,wu,wo) for t,s,r,wu,wo in d['cover']}
    cidx={k:i for i,k in enumerate(cov)}; nc=len(cov); nvar=nx+3*nc
    c=np.zeros(nvar); rows=[];lo=[];hi=[]
    ri=[];ci=[];vv=[]; r=0
    def add(coefs,l,u):
        nonlocal r
        for k,v in coefs: ri.append(r);ci.append(k);vv.append(v)
        lo.append(l);hi.append(u);r+=1
    idmap={s['id']:e for e,s in enumerate(d['staff'])}
    ub=np.ones(nvar); ub[nx:]=1e6
    for e,st in enumerate(d['staff']):
        offd=set(d['off'].get(st['id'],set()))
        if 0 in S and e==0: offd|={0,1,2}
        for t in range(H):
            add([(ix(e,t,s),1) for s in range(nsh)],0,1)
            if t in offd:
                for s in range(nsh): ub[ix(e,t,s)]=0
        for s,name in enumerate(sh):
            add([(ix(e,t,s),1) for t in range(H)],0,st['maxshifts'].get(name,H))
        mins=[d['shifts'][n][0] for n in sh]
        mx=st['maxmin']-(MIN_CUT if 3 in S and e<MIN_STAFF else 0)
        add([(ix(e,t,s),mins[s]) for t in range(H) for s in range(nsh)],st['minmin'],mx)
        for s1,n1 in enumerate(sh):
            for n2 in d['shifts'][n1][1]:
                s2=sh.index(n2)
                for t in range(H-1): add([(ix(e,t,s1),1),(ix(e,t+1,s2),1)],0,1)
        mc=st['maxcons']-(1 if 2 in S else 0)
        for t in range(H-mc):
            add([(ix(e,t+k,s),1) for k in range(mc+1) for s in range(nsh)],0,mc)
    for (t,s),(req,wu,wo) in cov.items():
        k=cidx[(t,s)]; si=sh.index(s)
        add([(ix(e,t,si),1) for e in range(ns)]+[(nx+k,1),(nx+nc+k,-1)],req,req)
        c[nx+nc+k]=wo
        if 1 in S and t<DEMAND_DAYS:   # shortfall against req+1 replaces the ordinary shortfall
            add([(ix(e,t,si),1) for e in range(ns)]+[(nx+2*nc+k,1)],req+1,np.inf); c[nx+2*nc+k]=wu
        else:
            c[nx+k]=wu; ub[nx+2*nc+k]=0
    const=0
    for sid,t,s,w in d['on']: c[ix(idmap[sid],t,sh.index(s))]-=w; const+=w
    for sid,t,s,w in d['offreq']: c[ix(idmap[sid],t,sh.index(s))]+=w
    integrality=np.zeros(nvar); integrality[:nx]=1
    res=milp(c,constraints=LinearConstraint(coo_matrix((vv,(ri,ci)),shape=(r,nvar)).tocsr(),lo,hi),integrality=integrality,bounds=Bounds(np.zeros(nvar),ub),options={'time_limit':float(__import__('os').environ.get('NRP_TL','120')),'mip_rel_gap':0.0})
    return (res.fun+const if res.fun is not None else None, res.status, None if res.mip_dual_bound is None else res.mip_dual_bound+const, res.mip_gap)
if __name__=='__main__':
    folder,out=sys.argv[1],sys.argv[2]; nums=[int(x) for x in sys.argv[3:]] or [1,2,3]
    games={}
    for k in nums:
        d=parse(pathlib.Path(folder)/f'Instance{k}.txt'); v={}
        for m in range(16):
            S={b for b in range(4) if m>>b&1}; v[m]=solve(d,S)
        games[k]=v; print(k,{m:(round(x[0],1) if x[0] is not None else None) for m,x in v.items()},flush=True)
    json.dump(games,open(out,'w'),indent=1)
