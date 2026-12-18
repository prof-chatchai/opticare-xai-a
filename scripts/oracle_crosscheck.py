"""R41: cross-check every coalition of selected R37 stressor games against the independent exhaustive oracle."""
import sys, json, itertools, scipy
root=sys.argv[1]; sys.path.insert(0,root)
from workforce_engine.game_xai import fixture, apply_events, EVENTS
from workforce_engine.solver import solve
from benchmarks.r35_exact_reference import exhaustive_primary
out=[]
for tasks in (4,6,8):
  for n in (1,2,3,4):
    for mix in ('FT4','FT2_PT4','PT8'):
      base=fixture('UC-03',mix,tasks); p=EVENTS[:n]
      for k in range(n+1):
        for c in itertools.combinations(p,k):
          sc=apply_events(base,c); r=solve(sc,time_limit=8.0)
          ex=exhaustive_primary(sc)['primary_unmet_optimum']
          milp=r['metrics']['primary_weighted_unmet_optimum'] if r['status']=='OPTIMAL' else None
          out.append({'tasks':tasks,'stressors':n,'mix':mix,'coalition':list(c),'status':r['status'],
                      'reason':str(r.get('reason'))[:120] if r['status']!='OPTIMAL' else '',
                      'milp_unmet':milp,'oracle_unmet':ex,'agree':milp==ex})
uniq={}
for o in out: uniq[(o['tasks'],o['mix'],tuple(o['coalition']))]=o
u=list(uniq.values())
s={'scipy':scipy.__version__,'coalition_solves':len(out),'unique_coalition_instances':len(u),
   'optimal':sum(o['status']=='OPTIMAL' for o in u),'agree':sum(o['agree'] for o in u),
   'disagree_optimal':[o for o in u if o['status']=='OPTIMAL' and not o['agree']],
   'not_optimal':[o for o in u if o['status']!='OPTIMAL']}
json.dump({'summary':s,'rows':u},open(sys.argv[2],'w'),indent=1)
print(json.dumps({k:(v if not isinstance(v,list) else len(v)) for k,v in s.items()}))
for o in s['disagree_optimal']+s['not_optimal']: print(o)
