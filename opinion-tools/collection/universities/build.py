import json,re,collections,sqlite3,glob,sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from group import who;import school as S
d=DB('대학별의견_미국정부의견',('us_regs_school','미국 연방정부 공개 의견 가운데 소속 대학을 스스로 밝힌 글 (regulations.gov)','https://www.regulations.gov (받은 사본: https://registry.opendata.aws/mirrulations/)','공공 기록 (Mirrulations: Public Domain Mark 1.0)','예','2026-12-31','글쓴이가 글에서 스스로 밝힌 신분만. 현재 재학생이면 학생, 교직원·졸업생이면 비학생.','대학 이름은 post_school 표. 미국정부의견.db에 이미 있던 글도 들어 있음(post_links의 same_as). 대학 전체의 여론이 아니라 그 대학 소속이라고 밝힌 사람의 의견.'),70)
d.c.executescript("create table schools(unitid text primary key,name text,state text,control text,level text,size text);create table post_school(post_id integer references posts,unitid text references schools,role text check(role in('학생','교직원','졸업생')),confidence text,evidence text,is_main integer);")
key=lambda t:re.sub(r'[^a-z]','',t.lower())[:180]
TT={'ED-2018-OCR-0064':('Title IX of the Education Amendments of 1972','대학이 성폭력·성차별 신고를 처리하는 절차를 바꾸는 규정안 (2018년 제안)'),'ED-2021-OCR-0166':('Nondiscrimination on the Basis of Sex in Education Programs or Activities Receiving Federal Financial Assistance','학교의 성차별·성폭력 처리 절차와 성별 정체성 보호를 다룬 규정안 (2022년 제안)'),'ED-2019-OPE-0080':('Eligibility of Faith-Based Entities','원문 제목은 종교 단체의 지원 자격. 의견은 대학의 표현의 자유와 종교 학생 동아리 이야기가 많음 (2020년 제안)'),'ED-2022-OPE-0157':('Direct Grant Programs, State-Administered Formula Grant Programs','대학이 종교 학생 동아리를 다른 동아리와 똑같이 대하게 한 규정을 없애는 안 (2023년 제안)')}
rows=[]
for f in glob.glob('raw/ED-*.jsonl'):
    for l in open(f):
        r=json.loads(l)
        if not r['org']:rows.append((TT[r['d']],r['date'] or '',r['comment'],None))
g=sqlite3.connect('gov.db');old={}
big={t[0] for t in TT.values()}
for ti,bd,y,t,uid in g.execute("select c.title,c.body,p.year,p.text,p.uid from posts p join contexts c using(context_id) order by p.id"):
    if ti in big:old[key(t)]=uid
    else:rows.append(((ti,bd),str(y or ''),t,uid))
rows.sort(key=lambda r:r[1]);K={};n0=0
for (ti,bd),dt,t,uid in rows:
    raw=re.sub(r'\s+',' ',re.sub(r'<[^>]{1,200}>',' ',html.unescape(html.unescape(t))))
    f=S.find(raw)
    if not f:continue
    n0+=1;x=re.sub(r"\bFrom: (?:[A-Z][\w.'’-]*,? ){2,4}(?=\()",'From: [name] ',clean(t,True))
    if len(x.split())<12 or BAD.search(x):continue
    f.sort(key=lambda z:['학생','교직원','졸업생'].index(z[1]));k=(key(x),f[0][0])
    if k in K:K[k][-1]+=1;continue
    K[k]=[ti,bd,dt,x,uid or old.get(key(x)),f,1]
C={};an=700_000_000
for ti,bd,dt,x,uid,f,n in K.values():
    y=int(dt[:4]) if dt[:4].isdigit() else None
    if ti not in C:C[ti]=d.ctx('regulation',ti,bd,'정부 규정안',y)
    an+=1;r=f[0][1];w=who(x);z,tr=(x,0) if len(x)<=2500 else (x[:2500].rsplit(' ',1)[0],1)
    i=d.post(context_id=C[ti],kind='public_comment',grp='학생' if r=='학생' else '비학생',grp_basis='글에서 스스로 밝힘: “'+clean(f[0][2],True)[:160]+'”',grp_confidence='높음' if w[0]==('학생' if r=='학생' else '비학생') else '중간',who={'학생':'대학(원)생','교직원':'대학 교직원','졸업생':'대학 졸업생'}[r],author_no=an,year=y,text=z,truncated=tr,same_text_count=n)
    if uid:d.link(i,'same_as',None,uid,'미국정부의견.db의 uid')
    for j,(u,ro,ev,cf) in enumerate(f):
        q=S.INFO[u];d.c.execute('insert or ignore into schools values(?,?,?,?,?,?)',(u,q['institution_name'],q['state'],q['control'],q['level'],q['size']))
        d.c.execute('insert into post_school values(?,?,?,?,?,?)',(i,u,ro,cf,clean(ev,True),int(j==0)))
d.c.executescript("create index i_ps on post_school(post_id);create index i_pu on post_school(unitid);create view posts_school_view as select p.*,c.title,s.name school,s.state,x.role,x.confidence school_confidence from posts p join contexts c using(context_id) join post_school x on x.post_id=p.id and x.is_main=1 join schools s using(unitid);")
d.close();print('대학을 밝힌 글',n0,'정리 후',len(K));print('애매해서 뺀 이름',S.AMB.most_common(12))
