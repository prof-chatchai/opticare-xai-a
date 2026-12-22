"""WP2: minimum disclosure on the NRP-derived games: independent box vs coupled (nesting between S and S+k), exhaustive over coordinate subsets.
Box = [min v, max v] of the game (hindsight, as in the archived experiment). Coupled: valid nesting v(S) <= v(S+k) for every restriction-type stressor k
(each stressor only restricts or raises penalties), applied on a matching: k = first stressor outside {i,j}; coordinate S with k in S pairs with S-k."""
import json, itertools, math, sys
from fractions import Fraction as F
raw=json.load(open(sys.argv[1])); n=4
def coords(i,j):
    rest=[k for k in range(n) if k not in (i,j)]; out=[]
    for r in range(len(rest)+1):
        for T in itertools.combinations(rest,r):
            m=sum(1<<k for k in T); w=F(math.factorial(r)*math.factorial(n-r-2),math.factorial(n-1)); out+= [(m|1<<i,w),(m|1<<j,-w)]
    return out
def bounds(co,v,lo,hi,comps,rev,coupled):
    L=U=F(0);done=set()
    if coupled:
        for a,b in comps:
            wa,wb=co[a],co[b]; la,ua=(rev[a],rev[a]) if a in rev else (lo,hi); lb,ub=(rev[b],rev[b]) if b in rev else (lo,hi)
            pts=[(x,y) for x in {la,ua,lb,ub} for y in {la,ua,lb,ub} if la<=x<=ua and lb<=y<=ub and x<=y]
            sc=[wa*x+wb*y for x,y in pts]; L+=min(sc);U+=max(sc);done|={a,b}
    for k in co:
        if k not in done:
            l,u=(rev[k],rev[k]) if k in rev else (lo,hi); L+=min(co[k]*l,co[k]*u);U+=max(co[k]*l,co[k]*u)
    return L,U
def mind(co,v,lo,hi,comps,coupled,sign):
    ks=list(co)
    for s in range(len(ks)+1):
        for K in itertools.combinations(ks,s):
            L,U=bounds(co,v,lo,hi,comps,{k:v[k] for k in K},coupled)
            if (sign>0 and L>0) or (sign<0 and U<0) or (sign==0 and L==0 and U==0): return s
tot=[0,0];rows=[]
for g,vals in raw.items():
    if any(x[0] is None or x[1]!=0 for x in vals.values()): print('instance',g,'skipped: infeasible or non-optimal coalition'); continue
    v={int(m):F(x[0]).limit_denominator(1000) for m,x in vals.items()}
    assert all(v[m]<=v[m|1<<k]+F(1,10**6) for m in v for k in range(n)),'nesting violated in game '+g
    lo,hi=min(v.values()),max(v.values())
    for i,j in itertools.combinations(range(n),2):
        c=coords(i,j); co={s:w for s,w in c}; truth=sum(w*v[s] for s,w in c); sign=(truth>0)-(truth<0)
        k=next(x for x in range(n) if x not in (i,j))
        comps=[(s^(1<<k),s) for s in co if (s>>k)&1 and (s^(1<<k)) in co]
        ind=mind(co,v,lo,hi,comps,False,sign); cp=mind(co,v,lo,hi,comps,True,sign)
        rows.append((g,i,j,sign,ind,cp)); tot[0]+=ind; tot[1]+=cp
print('comparisons',len(rows),'ties',sum(r[3]==0 for r in rows),'independent total',tot[0],'coupled total',tot[1],'improved',sum(r[5]<r[4] for r in rows),'worse',sum(r[5]>r[4] for r in rows))
for r in rows: print(r)
