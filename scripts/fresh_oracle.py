import sys,json,zipfile,pathlib,time
p=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(next((p/'original').iterdir())))
from workforce_engine.game_xai import fixture,apply_events
from benchmarks.r35_exact_reference import exhaustive_primary
z=zipfile.ZipFile(p.parent/'SNE27_original_coalition_audit.zip'); rows=json.loads(z.read('results.json'))['models']; out=[]
for r in rows:
 t=time.monotonic(); ex=exhaustive_primary(apply_events(fixture('UC-03',r['mix'],r['tasks']),r['coalition']))['primary_unmet_optimum']; out.append(dict(id=r['id'],fresh=ex,archived=r['oracle'],agree=ex==r['oracle'],seconds=time.monotonic()-t))
(p/'fresh_oracle.json').write_text(json.dumps(out,indent=2)); print('Fresh exhaustive oracle:',sum(x['agree'] for x in out),'/',len(out))
