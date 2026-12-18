import itertools as it, json, zipfile, math, pathlib, hashlib
from fractions import Fraction as F
p=pathlib.Path(__file__).resolve().parent.parent; base=p.parent
z=zipfile.ZipFile(base/'SNE27_original_coalition_audit.zip'); assert z.testzip() is None
r=json.loads(z.read('results.json'))['models']; z2=zipfile.ZipFile(base/'SNE28_bound_transfer_audit.zip'); assert z2.testzip() is None
edges=json.loads(z2.read('results.json'))['pairs']; events=['RN_ABSENCE','AUTHORITY_UNKNOWN','DAILY_LIMIT_ONE','DEMAND_PLUS_TWO']; out=[]
for t,m,n in it.product((4,6,8),('FT4','FT2_PT4','PT8'),range(2,5)):
 rows=[x for x in r if x['tasks']==t and x['mix']==m and set(x['coalition'])<=set(events[:n])]; v={x['id']:F(x['oracle']) for x in rows}; ss={x['id']:set(x['coalition']) for x in rows}; ids=list(v); lo,hi=min(v.values()),max(v.values()); es=[(e['a'],e['b'],e['changed']==0) for e in edges if e['a'] in v and e['b'] in v]; assert all(v[a]<=v[b] and (not eq or v[a]==v[b]) for a,b,eq in es)
 # Disjoint two-node components, including equality; exact extrema at interval endpoints.
 comps=[(a,b,eq) for a,b,eq in es]; used={x for a,b,_ in es for x in (a,b)}; assert len(used)==2*len(es)
 for i,j in it.combinations(events[:n],2):
  w={k:(F(math.factorial(len(s)-1)*math.factorial(n-len(s)-1),math.factorial(n-1))*(1 if i in s else -1) if (i in s)!=(j in s) else F(0)) for k,s in ss.items()}; truth=sum(w[k]*v[k] for k in ids); target=(truth>0)-(truth<0)
  def bounds(q,coupled):
   l={k:v[k] if k in q else lo for k in ids}; u={k:v[k] if k in q else hi for k in ids}; L=U=F(0); done=set()
   if coupled:
    for a,b,eq in comps:
     vals=sorted({l[a],u[a],l[b],u[b]}); scores=[w[a]*x+w[b]*y for x,y in it.product(vals,repeat=2) if l[a]<=x<=u[a] and l[b]<=y<=u[b] and (x==y if eq else x<=y)]; assert scores; L+=min(scores); U+=max(scores); done.update((a,b))
   for k in ids:
    if k not in done:L+=min(w[k]*l[k],w[k]*u[k]); U+=max(w[k]*l[k],w[k]*u[k])
   return L,U
  def ok(q,c):
   L,U=bounds(q,c);return L>0 if target==1 else U<0 if target==-1 else L==U==0
  mins=[]
  for c in (False,True):
   # Each component has at most two coordinates. Enumerate local choices,
   # combine exact extrema by cardinality using a Pareto frontier.
   groups=[(a,b) for a,b,eq in comps] if c else []
   used={k for g in groups for k in g}; groups += [(k,) for k in ids if k not in used]
   groups=[g for g in groups if any(w[k] for k in g)]
   L0,U0=bounds((),c); states={0:[(L0,U0,())]}; count=0
   for g in groups:
    opts=[]
    for k in range(len(g)+1):
     for q in it.combinations(g,k):
      L,U=bounds(q,c);opts.append((k,L-L0,U-U0,q));count+=1
    nxt={}
    for k,ls in states.items():
     for L,U,q in ls:
      for h,dL,dU,rq in opts:
       nxt.setdefault(k+h,[]).append((L+dL,U+dU,q+rq))
    states={}
    for k,ls in nxt.items():
     if target==1: states[k]=[max(ls,key=lambda x:x[0])]
     elif target==-1: states[k]=[min(ls,key=lambda x:x[1])]
     else: states[k]=[min(ls,key=lambda x:x[1]-x[0])]
   for size,ls in sorted(states.items()):
    L,U,q=ls[0]
    if (L>0 if target==1 else U<0 if target==-1 else L==U==0):
     assert ok(q,c);mins.append((size,list(q),count));break
   else: raise AssertionError('no certificate')
  if mins[1][0] is None:continue
  assert mins[1][0]<=mins[0][0];out.append(dict(game=[t,m,n],pair=[i,j],truth=str(truth),independent=mins[0],coupled=mins[1]))
summary={'pairs':len(out),'ties':sum(x['truth']=='0' for x in out),'independent':sum(x['independent'][0] for x in out),'coupled':sum(x['coupled'][0] for x in out),'improved':sum(x['coupled'][0]<x['independent'][0] for x in out),'local_options_tested':sum(x['independent'][2]+x['coupled'][2] for x in out)}
(p/'results.json').write_text(json.dumps({'summary':summary,'rows':out},indent=2));print(summary)
