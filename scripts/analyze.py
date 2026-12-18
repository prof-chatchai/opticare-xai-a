import json, pathlib, collections, csv, hashlib, zipfile
p=pathlib.Path(__file__).resolve().parent.parent; z=zipfile.ZipFile(p/'OptiCare_R35_verified_evidence.zip'); assert z.testzip() is None
for line in z.read('sne34_final/R35_SHA256SUMS').decode().splitlines():
 h,n=line.split(maxsplit=1); assert hashlib.sha256(z.read(n)).hexdigest()==h
r=json.loads(z.read('sne34_final/results.json'))['rows']; assert len(r)==90
G=collections.defaultdict(list)
for x in r:G[tuple(x['game'])].append(x)
rows=[]
for g,rr in G.items():
 a,b=[sum(x[k][0] for x in rr) for k in ('independent','coupled')]; u,v=[len(set().union(*(set(x[k][1]) for x in rr))) for k in ('independent','coupled')];rows.append([*g,len(rr),a,b,a-b,u,v])
with (p/'docs'/'game_summary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['tasks','mix','players','pairs','independent','coupled','saved','independent_union','coupled_union']);w.writerows(rows)
print('manifest verified; games',len(G),'sum',sum(x[4] for x in rows),sum(x[5] for x in rows),'union per game',sum(x[7] for x in rows),sum(x[8] for x in rows));print('positive games',sum(x[6]>0 for x in rows));print('leave-one-game-out range',min((24-x[6])/(505-x[4]) for x in rows),max((24-x[6])/(505-x[4]) for x in rows))
