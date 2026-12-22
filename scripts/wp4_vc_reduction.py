"""WP4 hardness check: reduction from Vertex Cover to minimum disclosure over a general linear-constraint evidence region.
Region P(K): x_u in [0,1] (vertex coordinates), z_e in [-M,1] (edge coordinates), constraints z_e >= -M + (M+1) x_u and z_e >= -M + (M+1) x_w
for each edge e=(u,w); coordinates in K are fixed at their true values (x_u=1, z_e=1). Functional f = sum_e z_e; true point all ones, f_true=|E|>0.
L(K)=min_{P(K)} f. Claim: L(K)>0  <=>  every edge has an endpoint in K or its own z_e in K; hence min |K| = vertex cover number.
Checked by exact LP for L(K) and exhaustive search over K on random small graphs."""
import itertools, random
import numpy as np
from scipy.optimize import linprog
random.seed(3)
def L_of(Vn,E,K):
    M=len(E); nv=Vn+len(E)
    c=np.zeros(nv); c[Vn:]=1
    A=[];b=[]
    for e,(u,w) in enumerate(E):
        for t in (u,w):   # z_e >= -M + (M+1) x_t   ->  (M+1) x_t - z_e <= M
            r=np.zeros(nv); r[t]=M+1; r[Vn+e]=-1; A.append(r); b.append(M)
    bounds=[(0,1)]*Vn+[(-M,1)]*len(E)
    bounds=[((1,1) if ('x',k) in K else bd) for k,bd in enumerate(bounds[:Vn])]+[((1,1) if ('z',e) in K else bd) for e,bd in enumerate(bounds[Vn:])]
    r=linprog(c,A_ub=np.array(A),b_ub=np.array(b),bounds=bounds,method='highs'); assert r.status==0
    return r.fun
def min_vc(Vn,E):
    for s in range(Vn+1):
        for S in itertools.combinations(range(Vn),s):
            if all(u in S or w in S for u,w in E): return s
bad=0;n=0
for _ in range(60):
    Vn=random.randint(3,6); allE=list(itertools.combinations(range(Vn),2)); E=random.sample(allE,random.randint(1,min(len(allE),8)))
    items=[('x',k) for k in range(Vn)]+[('z',e) for e in range(len(E))]
    best=None
    for s in range(len(items)+1):
        if any(L_of(Vn,E,set(K))>1e-9 for K in itertools.combinations(items,s)): best=s;break
    n+=1
    if best!=min_vc(Vn,E): bad+=1; print('MISMATCH',Vn,E,best,min_vc(Vn,E))
print('graphs',n,'mismatches',bad)
