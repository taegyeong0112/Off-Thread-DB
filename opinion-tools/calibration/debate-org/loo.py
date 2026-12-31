import json,numpy as np
r=json.load(open('r.json'));T=r['topics'];t=np.array([v['poll'] for v in T.values()]);rng=np.random.default_rng(1);out={}
for m in ['1 보정 전(전체 회원)','4d 나이·성별·정당·이념 가중치','5b 회귀 후 층화, 네 가지']:
    x=np.array([v[m] for v in T.values()]);p=[]
    for i in range(len(t)):
        k=np.arange(len(t))!=i;b,a=np.polyfit(x[k],t[k],1);p.append(a+b*x[i])
    e=abs(np.array(p)-t);d=e-abs(x-t);ix=rng.integers(0,len(t),(4000,len(t)))
    out[m]={'그대로':round(abs(x-t).mean(),1),'다른 13개 주제로 배운 뒤':round(e.mean(),1),'변화 95%':[round(float(q),1) for q in np.percentile(d[ix].mean(1),[2.5,97.5])],'기울기':round(float(np.polyfit(x,t,1)[0]),2),'상관':round(float(np.corrcoef(x,t)[0,1]),2)}
out['다른 13개 주제 여론조사 평균만 말하기']=round(np.mean([abs(np.delete(t,i).mean()-t[i]) for i in range(len(t))]),1)
print(json.dumps(out,ensure_ascii=False,indent=1));r['다른 주제로 배운 보정']=out;json.dump(r,open('r.json','w'),ensure_ascii=False,indent=1)
