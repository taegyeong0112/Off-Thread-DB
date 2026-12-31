"""다른 주제로 배우는 보정의 세 가지 꼴. 사용: python3 -I lean.py result.json"""
import json,sys,numpy as np
r=json.load(open(sys.argv[1]));T=r['topics'];t=np.array([v['poll'] for v in T.values()])-50
CON={'Death Penalty','Torture','Capitalism','Electoral College','Border Fence','War in Afghanistan'}  # 찬성이 보수 쪽인 주제(결과를 보기 전에 상식으로 정함)
s=np.array([-1 if k in CON else 1 for k in T]);rng=np.random.default_rng(1);ix=rng.integers(0,len(t),(4000,len(t)));out={}
F={'찬성 기준 직선(앞서 시험한 것)':lambda x:(np.c_[np.ones(len(x)),x],1),'진보 쪽 치우침만 빼기':lambda x:(np.c_[s],x),'50%로 끌어당기기만':lambda x:(np.c_[x],0),'진보 치우침 + 끌어당기기':lambda x:(np.c_[s,x],0)}
for m in ['1 보정 전(전체 회원)','5b 회귀 후 층화, 네 가지']:
    x=np.array([v[m] for v in T.values()])-50
    for n,f in F.items():
        A,off=f(x);off=off if n.startswith('진보 쪽') else 0*x;p=[]
        for i in range(len(t)):
            k=np.arange(len(t))!=i;b=np.linalg.lstsq(A[k],(t-off)[k],rcond=None)[0];p.append(A[i]@b+off[i])
        e=abs(np.array(p)-t);d=e-abs(x-t);out[m+' / '+n]={'전':round(abs(x-t).mean(),1),'후':round(e.mean(),1),'95%':[round(float(q),1) for q in np.percentile(d[ix].mean(1),[2.5,97.5])],'전체로 배운 값':np.round(np.linalg.lstsq(A,t-off,rcond=None)[0],2).tolist()}
print(json.dumps(out,ensure_ascii=False,indent=1))
