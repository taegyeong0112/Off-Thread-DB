"""커뮤니티마다 치우침을 따로 배운 보정 시험. 식: y = 50 + c(p-50) + b*s. s는 찬성이 진보 쪽이면 +1, 보수 쪽이면 -1(결과를 보기 전에 정함). 한 안건씩 빼고 배운다."""
import json,os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__));C=json.load(open(H+'/counts.json'));R=json.load(open(H+'/result.json'));K=list(R)
SIGN=dict(tariffs=-1,drugs=1,ai_rules=1,healthcare=1,unions=1,nuclear=-1,school_choice=-1,guns=1,gaza=-1,death_penalty=-1,ukraine=1,gambling=0)
y=np.array([R[k]['poll'] for k in K])-50;N=np.array([[sum(C[k][s]) for s in 'bh'] for k in K])
P=np.array([[100*C[k][s][0]/sum(C[k][s]) for s in 'bh'] for k in K])-50
def fit(p,s,y,m):
    if m=='none':return 1.,0.
    if m=='shrink':return float(np.clip(p@y/(p@p),0,1)),0.
    if m=='lean':return 1.,float(s@(y-p)/(s@s))
    X=np.c_[p,s];c,b=np.linalg.lstsq(X,y,rcond=None)[0]
    if not 0<=c<=1: c=float(np.clip(c,0,1));b=s@(y-c*p)/(s@s)
    return float(c),float(b)
def loo(p,s,m,ok):
    o=np.full(len(y),np.nan)
    for i in range(len(y)):
        t=ok&(np.arange(len(y))!=i)
        if ok[i]:c,b=fit(p[t],s[t],y[t],m);o[i]=c*p[i]+b*s[i]
    return np.clip(o,-50,50)
def run(sign,minn):
    s=np.array([sign[k] for k in K],float);ok=N>=minn;al=np.ones(len(y),bool)
    mix=np.nanmean(np.where(ok,P,np.nan),1);o={}
    for m in('none','shrink','lean','both'):
        o['섞고 '+m]=loo(mix,s,m,al)
        o['따로 '+m]=np.nanmean(np.c_[loo(P[:,0],s,m,ok[:,0]),loo(P[:,1],s,m,ok[:,1])],1)
    return o,s,ok
rng=np.random.default_rng(1);I=rng.integers(0,len(y),(5000,len(y)))
def show(o):
    base=abs(o['섞고 shrink']-y)
    for k,v in o.items():
        e=abs(v-y);q=np.percentile((e-base)[I].mean(1),[2.5,97.5]);print(f'  {k}: {e.mean():.1f}  지금 방식과 차이 {e.mean()-base.mean():+.1f} [{q[0]:+.1f},{q[1]:+.1f}] 더 가까움 {(e<base-1e-9).sum()}')
for mn in(1,5):
    print('한 커뮤니티 최소 글',mn);o,s,ok=run(SIGN,mn);show(o)
print('50%',abs(y).mean())
for j,n in enumerate(['블루스카이','해커뉴스']):
    t=ok[:,j];p=P[t,j];ss=s[t];yy=y[t]
    for m in('shrink','lean','both'):
        B=[fit(p[i],ss[i],yy[i],m) for i in(rng.integers(0,len(yy),(3000,len(yy)))) if (ss[i]!=0).any()]
        print(n,m,[round(v,2) for v in fit(p,ss,yy,m)],'95% c',np.percentile([b[0] for b in B],[2.5,97.5]).round(2),'b',np.percentile([b[1] for b in B],[2.5,97.5]).round(1))
    g=ss*(p-yy);print('  조사보다 진보 쪽',g[ss!=0].mean().round(1),(g[ss!=0]>0).sum(),'/',(ss!=0).sum())
for a in(dict(gambling=1),dict(gambling=-1),dict(ai_rules=0),dict(ukraine=0,nuclear=0)):
    o2,_,_=run({**SIGN,**a},5);print('방향 바꿈',a,{k:round(abs(v-y).mean(),1) for k,v in o2.items() if k in('섞고 shrink','따로 shrink','따로 lean','따로 both')})
o,_,_=run(SIGN,5)
for i,k in enumerate(K):print(k,'조사',round(y[i]+50),'따로',(P[i]+50).round(),*[f"{m} {o[m][i]+50:.0f}" for m in('섞고 shrink','따로 shrink','따로 lean','따로 both')])
print('--- 규칙: 95% 범위로 뚜렷할 때만 그 항을 쓴다(한 안건씩 빼고 매번 다시 판단)')
def rule(p,s,y,r):
    J=[i for i in r.integers(0,len(y),(1000,len(y))) if np.any(s[i]!=0)]
    q=lambda m,a:np.percentile([fit(p[i],s[i],y[i],m)[a] for i in J],[2.5,97.5])
    lo,hi=q('both',1)
    if lo>0 or hi<0:return 'both'
    if q('shrink',0)[1]<1:return 'shrink'
    return 'none'
s=np.array([SIGN[k] for k in K],float);ok=N>=5;out=np.full((len(K),2),np.nan);used=[[],[]];r=np.random.default_rng(2)
for j in(0,1):
    for i in range(len(K)):
        if not ok[i,j]:continue
        t=ok[:,j]&(np.arange(len(K))!=i);m=rule(P[t,j],s[t],y[t],r);used[j].append(m);c,b=fit(P[t,j],s[t],y[t],m);out[i,j]=c*P[i,j]+b*s[i]
    print(['블루스카이','해커뉴스'][j],'고른 항',{m:used[j].count(m) for m in set(used[j])},'한 곳만 쓴 오차',{m:round(float(np.nanmean(abs(loo(P[:,j],s,m,ok[:,j])-y))),1) for m in('none','shrink','lean','both')})
v=np.nanmean(out,1);e=abs(v-y);e0=abs(np.nanmean(np.where(ok,P,np.nan),1)-y);d=(e-e0)[I].mean(1)
print('규칙 적용 오차',e.mean().round(1),'보정 전과 차이',(e-e0).mean().round(1),np.percentile(d,[2.5,97.5]).round(1))
