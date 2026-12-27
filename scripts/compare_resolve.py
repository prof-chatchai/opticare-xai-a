"""Compare re-solved coalition values (SciPy 1.17.1) with the stored ones, set by set."""
import json,glob,os,re
S=dict(A='nrp_gap0',B='nrp_v2',sens10='nrp_sens10',local1='nrp_local1'); out={}
for t,d in S.items():
    for p in sorted(glob.glob(f'reports/nrp_recheck_1171/{t}/inst*.json')):
        g=re.findall(r'\d+',os.path.basename(p))[0]; q=f'candidate/primary/results/{d}/inst{g}.json'
        if not os.path.exists(q): out.setdefault(t,{})[g]='no stored values'; continue
        a,b=json.load(open(p))[g],json.load(open(q))[g]
        gap=[abs(v[0]-v[2]) for v in a.values() if v[0] is not None and v[2] is not None]
        out.setdefault(t,{})[g]=dict(values=len(a),equal=sum(k in b and a[k][0] is not None and b[k][0] is not None and round(a[k][0])==round(b[k][0]) for k in a),proved=sum(x<.5 for x in gap))
for t,v in out.items(): print(t,len(v),sum(x['values'] for x in v.values() if isinstance(x,dict)),sum(x['equal'] for x in v.values() if isinstance(x,dict)),sum(x['proved'] for x in v.values() if isinstance(x,dict)),{g:x for g,x in v.items() if not isinstance(x,dict) or x['equal']<x['values'] or x['proved']<x['values']})
json.dump(out,open('reports/resolve_comparison.json','w'),indent=1)  # run in the working folder that holds the re-solved files
