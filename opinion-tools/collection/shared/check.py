# 출처별 파일 전체 점검: 구조, 번호 겹침, 깨진 연결, 개인정보 모양, 겹친 글
import sqlite3,glob,re,collections,json,sys,hashlib,os
from common import SCHEMA
ref=sqlite3.connect(':memory:');ref.executescript(SCHEMA)
cols=lambda c:{t:[r[1] for r in c.execute(f'pragma table_info({t})')] for t, in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite%'")}
R=cols(ref);H=collections.defaultdict(list);rng=[];T=collections.Counter();out=[]
nk=lambda t:re.sub(r'[^a-z가-힣]','',t.lower())[:220]
for f in sorted(glob.glob(sys.argv[1]+'/*.db')):
    c=sqlite3.connect(f'file:{f}?mode=ro&immutable=1',uri=True);n=os.path.basename(f);e=[]
    if c.execute('pragma quick_check').fetchone()[0]!='ok':e.append('파일 손상')
    q=cols(c)
    for t in R:
        if q.get(t)!=R[t]:e.append(f'구조 다름 {t}: {set(R[t])^set(q.get(t,[]))}')
    lo,hi=c.execute('select min(id),max(id) from posts').fetchone();rng.append((lo,hi,n))
    one=lambda s:c.execute(s).fetchone()[0]
    for s,m in(("select count(*) from post_links where target_id is not null and target_id not in(select id from posts)",'깨진 연결'),("select count(*) from posts where context_id not in(select context_id from contexts)",'맥락 없는 글'),("select count(*)-count(distinct uid) from posts",'uid 겹침'),("select count(*) from posts where grp!='미상' and grp_basis is null",'구분 근거 빠짐'),("select count(*) from posts where own_stance is not null and own_stance_basis is null",'찬반 근거 빠짐'),("select count(*) from posts where length(trim(text))<5",'빈 글'),("select (select count(*) from axes)+(select count(*) from axis_scores)+(select count(*) from propositions)",'빈 표에 값 있음')):
        k=one(s)
        if k:e.append(f'{m} {k}')
    pii=collections.Counter()
    for i,g,t,l in c.execute('select id,grp,text,lang from posts'):
        if re.search(r'[\w.]+@[\w]+\.\w{2,}',t):pii['이메일']+=1
        if re.search(r'https?://|www\.\w',t):pii['링크']+=1
        if re.search(r'\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b|\b01\d[- ]\d{3,4}[- ]\d{4}\b',t):pii['전화번호 모양']+=1
        k=nk(t)
        if len(k)>=60:H[hashlib.md5(k.encode()).digest()[:8]].append((n,g))
    if pii:e.append(str(dict(pii)))
    G=dict(c.execute('select grp,count(*) from posts group by 1'));A=dict(c.execute('select grp,count(distinct author_no) from posts group by 1'));Y=c.execute('select min(year),max(year) from posts').fetchone()
    S=c.execute('select sum(own_stance is not null) from posts').fetchone()[0];L=one('select count(*) from post_links where target_id is not null')
    P=c.execute("select sum(year>=2018 and grp='학생'),sum(year>=2018 and grp='비학생') from posts").fetchone()
    out.append(dict(file=n,mb=round(os.path.getsize(f)/1e6,1),G=G,A=A,years=Y,stance=S,links=L,since2018=P,ctx=one('select count(*) from contexts'),problems=e));print(json.dumps(out[-1],ensure_ascii=False),flush=True)
rng.sort()
for a,b in zip(rng,rng[1:]):
    if a[1]>=b[0]:print('번호 겹침',a,b)
w=collections.Counter()
for v in H.values():
    if len(v)>1:
        fs=tuple(sorted({x[0] for x in v}));w[fs]+=len(v)-1
print('겹친 글(앞 220자 같음):',w.most_common(20))
for k in('학생','비학생','미상'):print(k,sum(o['G'].get(k,0) for o in out),'2018이후',sum((o['since2018'][0 if k=='학생' else 1] or 0) for o in out) if k!='미상' else '')
json.dump(out,open('/tmp/chk/check.json','w'),ensure_ascii=False)
