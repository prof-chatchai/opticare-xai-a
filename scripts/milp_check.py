import numpy as np, scipy, json, zipfile, io, pathlib,time
from scipy.optimize import milp,Bounds,LinearConstraint
p=pathlib.Path(__file__).resolve().parent.parent; z=zipfile.ZipFile(p.parent/'SNE27_original_coalition_audit.zip'); rows=json.loads(z.read('results.json'))['models']; out=[]
for r in rows:
 a=np.load(io.BytesIO(z.read(f"model_{r['id']:03}.npz")))
 for pre in (True,False):
  t=time.monotonic(); s=milp(a['c'],integrality=a['integrality'],bounds=Bounds(a['lb'],a['ub']),constraints=LinearConstraint(a['A'],a['lo'],a['hi']),options={'presolve':pre,'time_limit':3}); out.append(dict(id=r['id'],presolve=pre,status=int(s.status),objective=s.fun,oracle=r['oracle'],agree=bool(s.status==0 and abs(s.fun-r['oracle'])<1e-7),seconds=time.monotonic()-t))
summary={str(pre):{'n':sum(x['presolve']==pre for x in out),'agree':sum(x['presolve']==pre and x['agree'] for x in out),'optimal':sum(x['presolve']==pre and x['status']==0 for x in out)} for pre in (True,False)}
(p/'milp_results.json').write_text(json.dumps(dict(scipy=scipy.__version__,summary=summary,rows=out),indent=2)); print(scipy.__version__,summary)
