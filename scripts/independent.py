# Independent exhaustive subset check, using integer-scaled endpoint scores.
import itertools as it,json,zipfile,math,pathlib
from fractions import Fraction
p=pathlib.Path(__file__).resolve().parent.parent
r=json.loads(zipfile.ZipFile(p.parent/'SNE27_original_coalition_audit.zip').read('results.json'))['models']; edges=json.loads(zipfile.ZipFile(p.parent/'SNE28_bound_transfer_audit.zip').read('results.json'))['pairs']; ref=json.loads((p/'results.json').read_text())['rows']; out=[]
for row in ref:
 t,m,n=row['game']; i,j=row['pair']; ev=['RN_ABSENCE','AUTHORITY_UNKNOWN','DAILY_LIMIT_ONE','DEMAND_PLUS_TWO'][:n]; rr=[x for x in r if x['tasks']==t and x['mix']==m and set(x['coalition'])<=set(ev)]; v={x['id']:x['oracle'] for x in rr}; lo,hi=min(v.values()),max(v.values()); w={x['id']: (math.factorial(len(x['coalition'])-1)*math.factorial(n-len(x['coalition'])-1)*(1 if i in x['coalition'] else -1) if (i in x['coalition'])!=(j in x['coalition']) else 0) for x in rr}; truth=sum(w[k]*v[k] for k in v); counts=[]
 for coupled in (False,True):
  g=[(e['a'],e['b'],e['changed']==0) for e in edges if coupled and e['a'] in v and e['b'] in v]; used={k for a,b,_ in g for k in (a,b)}; g += [(k,) for k in v if k not in used]; g=[x for x in g if any(w[k] for k in x[:2] if k in v) ] if False else [x for x in g if any(w[k] for k in (x[:2] if len(x)==3 else x))]; opts=[]
  for x in g:
   keys=x[:2] if len(x)==3 else x; local=[]
   for mask in range(1<<len(keys)):
    bounds=[(v[k],v[k]) if mask>>h&1 else (lo,hi) for h,k in enumerate(keys)]; levels=set(it.chain.from_iterable(bounds)); vals=[sum(w[k]*z for k,z in zip(keys,point)) for point in it.product(levels,repeat=len(keys)) if all(a<=z<=b for z,(a,b) in zip(point,bounds)) and (len(keys)==1 or (point[0]==point[1] if x[2] else point[0]<=point[1]))]; local.append((mask.bit_count(),min(vals),max(vals)))
   opts.append(local)
  best=999
  for choice in it.product(*opts):
   c=sum(x[0] for x in choice)
   if c>=best:continue
   l=sum(x[1] for x in choice);u=sum(x[2] for x in choice)
   if (truth>0 and l>0) or (truth<0 and u<0) or (truth==0 and l==u==0):best=c
  counts.append(best)
 assert counts==[row['independent'][0],row['coupled'][0]],(row,counts)
 out.append({'game':row['game'],'pair':row['pair'],'minima':counts})
(p/'independent_results.json').write_text(json.dumps(out,indent=2));print('Independent exhaustive algorithm: 90/90 minima agree (same archived inputs).')
