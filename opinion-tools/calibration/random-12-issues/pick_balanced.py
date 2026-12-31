"""보정 후 비율에 맞게 고른 표본과, 전체 글에 가중치를 붙인 판. python3 pick_balanced.py DB폴더"""
import hashlib,json,os,random,sqlite3,sys,html,re
H=os.path.dirname(os.path.abspath(__file__));DB=sys.argv[1]
R=json.load(open(H+'/result.json'));L=json.load(open(H+'/labels.json'))
F={'b':('커뮤니티_블루스카이','블루스카이'),'h':('커뮤니티_해커뉴스_사회이슈','해커뉴스')}
A={'tariffs':('관세 인상','반대','찬성'),'drugs':('대마초 합법화','반대','찬성'),'ai_rules':('AI 규제 강화','반대','찬성'),'healthcare':('정부의 의료 보장','반대','찬성'),
'unions':('노동조합','반대','찬성'),'nuclear':('원자력 확대','반대','찬성'),'school_choice':('사립학교 바우처','반대','찬성'),'guns':('총기 규제 강화','반대','찬성'),
'gaza':('미국의 이스라엘 지원','반대','찬성'),'death_penalty':('사형','반대','찬성'),'ukraine':('우크라이나 군사 지원','반대','찬성'),'gambling':('도박·스포츠 베팅 허용','반대','찬성')}
con={k:sqlite3.connect(f'file:{DB}/{v[0]}.db?mode=ro',uri=True) for k,v in F.items()}
def post(x,w,t):
    r=con[x['c']].execute("""select p.uid,p.text,c.title,p.kind,p.year,p.lang,p.grp,s.name,s.url,s.license from posts p left join contexts c using(context_id) join sources s on s.source_id=p.source_id where p.id=?""",(x['id'],)).fetchone()
    if not r or hashlib.sha256(r[1].encode()).hexdigest()[:16]!=x['sha']: raise SystemExit('DB의 글 번호가 채점 때와 다릅니다. labels.json의 sha(본문)로 id를 다시 맞춰야 합니다.')
    return dict(id=r[0],text=html.unescape(r[1]),text_cut=False,context=r[2] if x['c']=='h' else None,kind=r[3],genre='인터넷',group=r[6],year=r[4],lang=r[5],
      source=dict(file=F[x['c']][0],name=r[7],url=r[8],license=r[9]),community=F[x['c']][1],scores={'stance':x['label']},direct=x['direct'],weight=w)
def choose(P,M,q,rng):
    """찬성 비율이 q에 가장 가까우면서 가장 큰 표본. 모자란 쪽은 다 쓰고 넉넉한 쪽은 안건에 직접 답한 글부터, 두 커뮤니티를 고르게 뽑는다."""
    p,m=len(P),len(M)
    if not p or not m: return None
    a,b=(p,max(1,round(p*(1-q)/q))) if p*(1-q)/q<=m else (max(1,round(m*q/(1-q))),m)
    sel=[]
    for S,n in((P,a),(M,b)):
        pool=rng.sample(S,len(S));t=[]
        while len(t)<n:
            d=[x for x in pool if x['direct']] or pool
            x=min(d,key=lambda x:sum(y['c']==x['c'] for y in t+sel));t.append(x);pool.remove(x)
        sel+=t
    return sel
S=[]
for i,(name,lo,hi) in A.items():
    rng=random.Random('보정표본-'+i);q=R[i]['after']/100
    X=[x for x in L if x['i']==i and x['label']];P=[x for x in X if x['label']>0];M=[x for x in X if x['label']<0]
    b=R[i]['before']/100;nc={c:sum(x['c']==c for x in X) for c in 'bh'}
    sel=choose(P,M,q,rng)
    W=[(x,(.5/nc[x['c']])*((q/b if x['label']>0 else (1-q)/(1-b)) if P and M else 1)*len(X)) for x in X]
    s=sum(w for _,w in W);ws=sum(w for x,w in W if x['label']>0)/s
    ess=s*s/sum(w*w for _,w in W)
    base=dict(version='axis-points-1',topic=name,axes=[dict(id='stance',name='입장',low=lo,high=hi)],scored_by='Claude가 글마다 한 번 읽고 채점. 찬성 1, 반대 -1만 있음. direct=false는 안건을 직접 말하지 않아 말투로 짐작한 글',
      note='찬성 비율을 보정 후 값에 맞춘 표본. 무작위 표본이 아니며 비율은 추정값이다.',
      calibration=dict(before=round(b*100,1),after=round(q*100,1),poll=round(R[i]['poll'],1)))
    for kind,pts in(('선택',sel and [post(x,1.0,name) for x in sel]),('가중치',[post(x,round(w,4),name) for x,w in W])):
        if pts is None: continue
        os.makedirs(f'{H}/보정표본/{kind}',exist_ok=True)
        up=sum(p['weight'] for p in pts if p['scores']['stance']>0)/sum(p['weight'] for p in pts)
        if abs(up-q)>=.05: base['note']='반대 글이 없어 보정 비율에 맞추지 못했다. 가중치는 두 커뮤니티를 반반으로 맞춘 것뿐이다.'
        json.dump(dict(base,counts=dict(points=len(pts),support=sum(p['scores']['stance']>0 for p in pts),oppose=sum(p['scores']['stance']<0 for p in pts),support_share=round(up*100,1),reaches_target=abs(up-q)<.05),points=pts),open(f'{H}/보정표본/{kind}/points_{i}.json','w'),ensure_ascii=False,indent=1)
    S.append(dict(issue=i,name=name,support=len(P),oppose=len(M),target=q*100,poll=R[i]['poll'],before=b*100,sel=len(sel) if sel else 0,sel_p=sum(x['label']>0 for x in sel) if sel else 0,share=100*sum(x['label']>0 for x in sel)/len(sel) if sel else None,wshare=ws*100,direct=sum(x['direct'] for x in sel) if sel else 0,ess=ess,maxw=max(w for _,w in W),bs=sum(x['c']=='b' for x in sel) if sel else 0))
json.dump(S,open(H+'/보정표본/summary.json','w'),ensure_ascii=False,indent=1)
for s in S: print({k:round(v,1) if isinstance(v,float) else v for k,v in s.items()})
print(sum(s['sel'] for s in S))
