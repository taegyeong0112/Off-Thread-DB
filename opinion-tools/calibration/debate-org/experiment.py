"""커뮤니티 회원 구성 보정 시험. 사용: python3 -I experiment.py raw.zip result.json
자료: debate.org 회원 소개(https://zenodo.org/records/13887286). 나이·성별·지지 정당은 회원이 직접 적은 것만 쓴다.
글을 사람별로 묶지 않는다. 활동량은 회원 소개에 공개된 숫자를 쓴다. 결과에는 합계만 저장한다."""
import sys,json,re,zipfile
import numpy as np
from scipy.optimize import minimize
rng=np.random.default_rng(7)
# 여론조사: 찬성, 반대(%), 조사
POLL={'Gay Marriage':(55,42,'Gallup 2014'),'Death Penalty':(63,33,'Gallup 2014'),'Abortion':(47,46,'Gallup 2014 (pro-choice/pro-life)'),
'Medical Marijuana':(73,23,'Pew 2010'),'Torture':(53,42,'Pew 2011'),'Global Warming Exists':(67,26,'Pew 2013'),'National Health Care':(45,52,'Gallup 2014'),
'Smoking Ban':(56,44,'Gallup 2014'),'Labor Union':(53,38,'Gallup 2014'),'Capitalism':(61,31,'Gallup 2012'),'Socialism':(39,54,'Gallup 2012'),
'Electoral College':(35,62,'Gallup 2011'),'Border Fence':(46,48,'Pew 2015'),'War in Afghanistan':(48,49,'Gallup 2014 (실수 아님/실수)')}
T=list(POLL);truth=np.array([POLL[t][0]/(POLL[t][0]+POLL[t][1]) for t in T])*100
# 2012년 출구조사 구성 (Roper Center)
TARGET={'age':[.19,.27,.38,.16],'sex':[.47,.53],'party':[.38,.32,.30],'ideo':[.25,.41,.34]}
U=json.load(zipfile.ZipFile(sys.argv[1]).open('raw/users.json'))
yrs=lambda s:int(m[1]) if (m:=re.match(r'(\d+) Year',(s or '').title())) else 0
L={'Liberal','Progressive','Socialist','Green','Communist','Labor'}
rows=[]
for v in U.values():
    y=[{'Pro':1.,'Con':0.}.get(v['big_issues_dict'].get(t),np.nan) for t in T]
    if np.isnan(y).all():continue
    m=re.match(r'(\d{1,3})-year old',v.get('description')or'');a=int(m[1])-yrs(v['last_online']) if m else -1
    age=np.nan if a<0 or a>90 else -1 if a<18 else 0 if a<30 else 1 if a<45 else 2 if a<65 else 3
    sex={'Male':0,'Female':1}.get(v['gender'],np.nan);p=v['party'];i=v['political_ideology']
    party=np.nan if p=='Not Saying' else 0 if p=='Democratic Party' else 1 if p in('Republican Party','Tea Party Patriots') else 2
    ideo=np.nan if i=='Not Saying' else 0 if i in L else 2 if i=='Conservative' else 1
    act=sum(int(v[k].replace(',','') or 0) for k in('number_of_all_debates','number_of_opinion_arguments','number_of_voted_debates','number_of_poll_votes'))
    rows.append([age,sex,party,ideo,act]+y)
D=np.array(rows,float);X=dict(zip(('age','sex','party','ideo'),D[:,:4].T));act=D[:,4];Y=D[:,5:]
def rake(idx,vs,cap=None):
    w=np.ones(len(idx))
    for _ in range(200):
        for v in vs:
            x=X[v][idx]
            for k,t in enumerate(TARGET[v]):
                s=x==k
                if s.any():w[s]*=t*w.sum()/w[s].sum()
        w/=w.mean()
        if cap:w=np.minimum(w,cap)
    return w
def est(idx,w):
    y=Y[idx];o=~np.isnan(y);return 100*np.nansum(y*w[:,None],0)/(o*w[:,None]).sum(0)
def boot(e,B=4000):
    a=abs(e-truth);i=rng.integers(0,len(T),(B,len(T)));return [round(x,1) for x in np.percentile(a[i].mean(1),[2.5,97.5])]
R={'members':len(D),'topics':{t:{'poll':round(truth[j],1),'source':POLL[t][2]} for j,t in enumerate(T)},'methods':{}}
def add(name,idx,w):
    e=est(idx,w);R['methods'][name]={'n':len(idx),'n_eff':round(w.sum()**2/(w**2).sum()),'mae':round(abs(e-truth).mean(),1),'mae_range':boot(e),'bias':round((e-truth).mean(),1),'closer_topics':int((abs(e-truth)<abs(raw-truth)).sum())}
    for j,t in enumerate(T):R['topics'][t][name]=round(e[j],1)
    return e
al=np.arange(len(D));raw=est(al,np.ones(len(D)));add('1 보정 전(전체 회원)',al,np.ones(len(D)))
ad=np.where(X['age']>=0)[0];add('2 성인만',ad,np.ones(len(ad)))
S2=np.where((X['age']>=0)&~np.isnan(X['sex']))[0];add('3a 나이·성별 적은 성인, 가중치 없음',S2,np.ones(len(S2)));add('3b 나이·성별 가중치',S2,rake(S2,['age','sex']))
S4=np.where((X['age']>=0)&~np.isnan(X['sex'])&~np.isnan(X['party'])&~np.isnan(X['ideo']))[0]
add('4a 네 가지 다 적은 성인, 가중치 없음',S4,np.ones(len(S4)));add('4b 나이·성별 가중치',S4,rake(S4,['age','sex']))
add('4c 나이·성별·정당 가중치',S4,rake(S4,['age','sex','party']));full=add('4d 나이·성별·정당·이념 가중치',S4,rake(S4,['age','sex','party','ideo']))
add('4e 4d, 한 사람 무게 최대 5배',S4,rake(S4,['age','sex','party','ideo'],5))
# 부분 끌어당김 회귀 + 사후 층화 (MRP의 간단한 판): 칸마다 찬성률을 추정해 목표 구성으로 합친다
from itertools import product
V=['age','sex','party','ideo'];cells=np.array(list(product(range(4),range(2),range(3),range(3))));cw=np.prod([np.array(TARGET[v])[cells[:,i]] for i,v in enumerate(V)],0)
hot=lambda M:np.concatenate([np.ones((len(M),1))]+[(M[:,i][:,None]==np.arange(len(TARGET[v]))).astype(float) for i,v in enumerate(V)],1)
def mrp(idx,vs,lam=1.):
    M=np.stack([X[v][idx] if v in vs else np.zeros(len(idx)) for v in V],1);A=hot(M);P=hot(np.where([v in vs for v in V],cells,0));out=[]
    for j in range(len(T)):
        y=Y[idx,j];o=~np.isnan(y);a,b=A[o],np.zeros(A.shape[1]);y=y[o];L2=np.r_[1e-6,np.full(A.shape[1]-1,lam)]
        for _ in range(30):
            q=1/(1+np.exp(-a@b));b=b-np.linalg.solve((a*(q*(1-q))[:,None]).T@a+np.diag(L2),a.T@(q-y)+L2*b)
        out.append(100*(cw@(1/(1+np.exp(-P@b))))/cw.sum())
    return np.array(out)
def addm(name,e,idx):
    R['methods'][name]={'n':len(idx),'n_eff':None,'mae':round(abs(e-truth).mean(),1),'mae_range':boot(e),'bias':round((e-truth).mean(),1),'closer_topics':int((abs(e-truth)<abs(raw-truth)).sum())}
    for j,t in enumerate(T):R['topics'][t][name]=round(e[j],1)
addm('5a 회귀 후 층화, 나이·성별',mrp(S4,['age','sex']),S4);addm('5b 회귀 후 층화, 네 가지',mrp(S4,V),S4)
addm('0 무조건 50%라고 하기',np.full(len(T),50.),al)
base=est(S4,np.ones(len(S4)));i=rng.integers(0,len(T),(4000,len(T)))
pair=lambda e:[round(float(x),1) for x in (lambda d:(d.mean(),*np.percentile(d[i].mean(1),[2.5,97.5])))(abs(e-truth)-abs(base-truth))]
R['같은 사람들끼리 비교한 오차 변화(4a 대비, 95% 범위)']={'4b':pair(est(S4,rake(S4,['age','sex']))),'4d':pair(full),**{f'최대 {c}배':pair(est(S4,rake(S4,V,c))) for c in(2,3,5,10,20)},'5a':pair(mrp(S4,['age','sex'])),'5b':pair(mrp(S4,V)),**{f'5b 끌어당김 {l}':pair(mrp(S4,V,l)) for l in(.1,10,50)}}
R['composition']={v:[round(float((X[v][ad]==k).sum()/np.isin(X[v][ad],range(len(TARGET[v]))).sum()),3) for k in range(len(TARGET[v]))] for v in TARGET}
# 커뮤니티 단위 가중치: 구성이 다른 가상 커뮤니티를 만들고 구성표만 보고 무게를 정한다
def onehot(i,vs):return np.concatenate([[(X[v][i]==k).mean() for k in range(len(TARGET[v]))] for v in vs])
def mix(C,tg,lam=.02):
    k=len(C);f=lambda w:((w@C-tg)**2).sum()+lam*((w-1/k)**2).sum()
    return minimize(f,np.ones(k)/k,bounds=[(0,1)]*k,constraints={'type':'eq','fun':lambda w:w.sum()-1}).x
sim={}
for K in(3,6,12):
  for vs in(['age','sex'],['age','sex','party','ideo']):
    A=[]
    for r in range(200):
        com=[]
        for _ in range(K):
            p=np.ones(len(S4))
            for v in TARGET:p*=np.exp(rng.normal(0,1,len(TARGET[v])))[X[v][S4].astype(int)]
            com.append(S4[rng.choice(len(S4),600,p=p/p.sum())])
        E=np.array([est(c,np.ones(600)) for c in com]);C=np.array([onehot(c,vs) for c in com]);w=mix(C,np.concatenate([TARGET[v] for v in vs]))
        pool=E.mean(0);A.append([abs(E-truth).mean(),abs(pool-truth).mean(),abs(w@E-truth).mean()])
    sim[f'{K}곳, '+'·'.join(vs)]=dict(zip(('한 곳만','똑같이 섞기','구성 가중치'),np.round(np.mean(A,0),1).tolist()))
R['community_sim']=sim
# 많이 쓰는 회원: 활동량만큼 센 값과 회원당 한 번 센 값
o=np.argsort(-act);H=o[:len(o)//4];Lw=o[len(o)//4:];top=act[H].sum()/act.sum();d=est(H,np.ones(len(H)))-est(Lw,np.ones(len(Lw)))
ea=est(al,act)
R['heavy']={'상위25% 활동 비중':round(float(top),3),'활동량대로 셀 때 실질 인원':round(act.sum()**2/(act**2).sum()),'전체':len(D),'활동량대로 센 값의 여론조사 오차':round(abs(ea-truth).mean(),1),
 '회원당 한 번과의 평균 차이':round(abs(ea-raw).mean(),1),'최대 차이':round(abs(ea-raw).max(),1),'상위25%와 나머지의 입장 차이 표준편차(p)':round(float(np.sqrt((d**2).mean())),1),'주제별 차이':dict(zip(T,np.round(d,1).tolist()))}
json.dump(R,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
