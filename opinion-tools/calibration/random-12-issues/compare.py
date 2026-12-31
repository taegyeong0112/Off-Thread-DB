"""counts.json(커뮤니티별 찬/반 글 수) + 여론조사 -> 보정 전/후 비교표. c는 매번 나머지 11개 안건에서만 배움."""
import json,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); C=json.load(open(H+'/counts.json'))
POLL={'tariffs':(37,60),'drugs':(68,30),'ai_rules':(62,19),'healthcare':(66,33),'unions':(71,21),'nuclear':(59,39),
'school_choice':(42,39),'guns':(56,42),'gaza':(37,57),'death_penalty':(49,45),'ukraine':(61,33),'gambling':(7,43)}
K=list(POLL)
def loo(p,y):
    out=[];cs=[]
    for i in range(len(p)):
        m=np.arange(len(p))!=i;x=p[m]-50;c=np.clip((x@(y[m]-50))/(x@x),0,1);cs.append(c);out.append(50+c*(p[i]-50))
    return np.array(out),np.array(cs)
y=np.array([100*a/(a+b) for a,b in POLL.values()])
n=np.array([[sum(C[k]['b']),sum(C[k]['h'])] for k in K])
f=np.array([[100*C[k][s][0]/sum(C[k][s]) for s in 'bh'] for k in K])
def rep(name,p,y=y):
    q,c=loo(p,y);e0=abs(p-y);e1=abs(q-y);rng=np.random.default_rng(1)
    d=[np.mean((e1-e0)[rng.integers(0,len(y),len(y))]) for _ in range(5000)]
    print(f"{name}: 전 {e0.mean():.1f} 후 {e1.mean():.1f} 50% {abs(50-y).mean():.1f} c {c.min():.2f}-{c.max():.2f} 나아짐 {(e1<e0).sum()}/{len(y)} 변화95% {np.percentile(d,2.5):.1f}~{np.percentile(d,97.5):.1f} 다수편 일치 {((p>50)==(y>50)).sum()} 후vs50% 이긴 수 {(e1<abs(50-y)).sum()}")
    return q
mix=f.mean(1);q=rep('반반',mix)
for i,k in enumerate(K): print(k,n[i],f[i].round(0),'전 %.0f 후 %.0f 조사 %.0f 차이 %.0f -> %.0f'%(mix[i],q[i],y[i],abs(mix[i]-y[i]),abs(q[i]-y[i])))
rep('글 합침',(f*n).sum(1)/n.sum(1)); rep('블루스카이만',f[:,0]); rep('해커뉴스만',f[:,1])
y2=y.copy();y2[K.index('ukraine')]=50;rep('우크라 무기 문항이면(약 50)',mix,y2)
y3=y.copy();y3[K.index('guns')]=100*56/71;rep('총기 유지 제외',mix,y3)
m=n.min(1)>=5;print('양쪽 5글 이상',[K[i] for i in np.where(m)[0]]);rep('양쪽 5글 이상',mix[m],y[m])
json.dump({k:dict(n=n[i].tolist(),bluesky=f[i,0],hn=f[i,1],before=mix[i],after=q[i],poll=y[i]) for i,k in enumerate(K)},open(H+'/result.json','w'),indent=1)
