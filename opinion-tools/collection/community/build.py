# raw/*.jsonl → 커뮤니티별 DB. python3 build.py bluesky|lemmy|stackexchange|hackernews
import json,sys,re,os,csv,glob,collections
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from group import who;import issues as I
from stance import ST,SIDE
N=sys.argv[1]
CF={'bluesky':(71,'커뮤니티_블루스카이','Bluesky 공개 글 (2025-12~2026-12, 사회 이슈 검색)','https://bsky.app (공식 API api.bsky.app)','개발자 규칙: 삭제 요청을 처리할 방법이 있어야 함. 글의 저작권은 쓴 사람','링크와 짧은 인용만. 원문 묶음을 공개 레포에 올리지 말 것'),
'lemmy':(72,'커뮤니티_레미','Lemmy 이슈 글의 댓글 (lemmy.world에서 본 여러 서버)','https://lemmy.world (공식 API)','약관에 수집·재배포 규정 없음. robots.txt 60초 간격 지킴. 글의 저작권은 쓴 사람','원문 묶음을 공개 레포에 올리지 말 것'),
'stackexchange':(73,'커뮤니티_스택익스체인지_최근','Stack Exchange 9개 게시판의 사회 이슈 질문·답변 (주로 2026-04 이후)','https://api.stackexchange.com','CC BY-SA 4.0. 공개할 때 원글 주소와 글쓴이 표시 필요','조건부 (출처 표시, 같은 조건)'),
'hackernews':(74,'커뮤니티_해커뉴스_사회이슈','Hacker News 사회 이슈 글타래의 댓글 (2025-01~2026-08, 그 뒤는 실행한 날 순위에 있던 글)','https://news.ycombinator.com (공식 API, 옛 글은 huggingface.co/datasets/open-index/hacker-news)','사본은 ODC-By 1.0. 댓글의 저작권은 쓴 사람','원문을 공개 레포에 올리지 말 것')}[N]
no,fn,name,url,lic,pub=CF
d=DB(fn,('c_'+N,name,url,lic,pub,'2026-12-31','글쓴이가 글에서 스스로 밝힌 신분만 사용. 밝히지 않았으면 미상.','글쓴이 이름·번호는 받지 않음(author_no 비어 있음). 같은 사람이 여러 글을 썼을 수 있음. 이슈 판별은 단어 기준(issues 표). 커뮤니티 이용자의 의견이며 전체 여론이 아님.'),no)
d.c.executescript('''create table issues(issue text primary key,name text,question text,words text);
create table post_issues(post_id integer references posts,issue text references issues,basis text);
create table post_meta(post_id integer primary key references posts,community text,kind text,created_utc text,collected_utc text,likes integer,dislikes integer,replies integer,shares integer,bot_label integer,link_share integer,repeat_n integer,query text,stance_query text);
create table stance_queries(issue text,side text,query text);
create table searches(community text,issue text,query text,sort text,since text,until text,hits integer,got integer,new integer,at text,error text);
create table community_stats(community text,metric text,value real,date text,url text);''')
d.c.executemany('insert into issues values(?,?,?,?)',[(a,b,c,e) for a,b,c,e,_ in I.L])
d.c.executemany('insert into stance_queries values(?,?,?)',[(k,x,q) for q,(k,x) in SIDE.items()] if N=='bluesky' else [])
fs=['raw/%s.jsonl'%N]+(sorted(glob.glob('hnold/*.jsonl'))+sorted(glob.glob('hntext/*.jsonl')) if N=='hackernews' else [])
PT={}
if N=='bluesky':
    for l in open('raw/bluesky_parents.jsonl'):
        r=json.loads(l);PT[r['id']]=r['text']
def cl(t):
    t=re.sub(r'<pre>.*?</pre>',' [코드] ',t or '',flags=re.S);t=re.sub(r'<a [^>]*>.*?</a>',' [link] ',t,flags=re.S);t=re.sub(r'!?\[([^\]]*)\]\(https?:[^)]*\)',r'\1 [link]',t)
    t=re.sub(r'\b[\w-]+(?:\.[\w-]+)+/\S*(?:\.\.\.|…)?','[link]',t);t=clean(t,True);return re.sub(r'@[\w-]+(?:\.[\w-]+)*(?:@[\w.-]+)?','@[name]',re.sub(r'\b[\w-]+(?:\.[\w-]+)*\.bsky\.social\b','[name]',t))
noq=lambda t:re.sub(r'(?:^|<p>|\n)\s*(?:&gt;|>).*?(?=<p>|\n|$)',' ',t or '',flags=re.S)
R=[];S=set();drop=collections.Counter()
for f in fs:
    for l in open(f):
        r=json.loads(l)
        if r['id'] in S:continue
        S.add(r['id']);t=cl(r['text'])
        if N=='bluesky':
            T=I.tag(html.unescape(r['text'])+' . '+(r.get('link_title') or ''));B={k:'글' for k in T}
            if r.get('query') in SIDE:B.setdefault(r['q'],'찬반 검색어')
            elif r['q'] not in T:drop['검색에는 걸렸지만 본문에 이슈 단어 없음']+=1;continue
        else:
            B={k:'제목' for k in I.tag(r['title'])}
            for k in I.tag(t):B.setdefault(k,'글')
            if not B:drop['이슈 단어 없음']+=1;continue
        if len(t.replace('[link]','').split())<4:drop['4단어 미만']+=1;continue
        if BAD.search(t) or BAD.search(r.get('title') or ''):drop['성적·비하 표현']+=1;continue
        if I.PRIV.search(t):drop['개인의 병·피해 이야기']+=1;continue
        R.append((r,t,B))
key=lambda t:re.sub(r'\W','',t.lower());C=collections.Counter(key(t) for _,t,_ in R)
R.sort(key=lambda z:z[0]['created']);X={};M={}
U=csv.writer(open(OUT+f'원글번호_{fn}.csv','w'));U.writerow(['post_id','url'])
for r,t,B in R:
    y=int(r['created'][:4])
    if N=='bluesky':ck=r['q'];ti='Bluesky 검색: '+I.KO[ck];kd='search'
    else:ck=r['root'];ti=clean(r['title']);kd='question' if N=='stackexchange' else 'thread'
    if ck not in X:X[ck]=d.ctx(kd,ti,None,', '.join(I.KO[k] for k in (B if N=='bluesky' else I.tag(r['title']))) or None,None if N=='bluesky' else y)
    w=who(cl(noq(r['text'])));z,tr=(t,0) if len(t)<=2500 else (t[:2500].rsplit(' ',1)[0],1);n=C[key(t)]
    i=d.post(context_id=X[ck],kind={'질문':'question','답변':'answer','새 글':'post','인용':'quote_post'}.get(r['kind'],'comment'),grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],year=y,lang=r.get('lang') or 'en',text=z,truncated=tr,same_text_count=n)
    M[r['id']]=i;M[r.get('num') or r['id']]=i;U.writerow([i,r['id']])
    for k,b in B.items():d.c.execute('insert into post_issues values(?,?,?)',(i,k,b))
    ls=int(bool(r.get('link_title')) or '[link]' in t)
    d.c.execute('insert into post_meta values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(i,r['community'],r['kind'],r['created'][:19]+'Z',r['collected'],r.get('likes'),r.get('dislikes'),r.get('replies'),r.get('shares'),int(bool(r.get('bot'))),ls,n,r.get('query'),SIDE.get(r.get('query'),(0,None))[1]))
for r,t,B in R:
    if r.get('parent'):
        pt=PT.get(r['parent']);d.link(M[r['id']],'replies_to',M.get(r['parent']),cl(pt)[:500] if pt else None,'API의 윗글 번호')
q=f'raw/{N}_searches.jsonl'
for l in open(q):
    r=json.loads(l);d.c.execute('insert into searches values(?,?,?,?,?,?,?,?,?,?,?)',(r.get('community') or 'Bluesky',r.get('issue'),r.get('query') or r.get('post'),r.get('sort'),r.get('since'),r.get('until'),r.get('hits'),r.get('got') or r.get('questions') or r.get('stories'),r.get('new'),r['at'],r.get('error')))
if os.path.exists('stats.json'):
    for s in json.load(open('stats.json')):
        if s[5]==N:d.c.execute('insert into community_stats values(?,?,?,?,?)',s[:5])
d.c.executescript('create index i_pi on post_issues(issue,post_id);create index i_pi2 on post_issues(post_id);create view posts_issue_view as select p.*,c.title,m.community,m.created_utc,m.likes,m.link_share,m.bot_label,m.repeat_n,m.query,m.stance_query,i.issue,i.basis issue_basis from posts p join contexts c using(context_id) join post_meta m on m.post_id=p.id join post_issues i on i.post_id=p.id;')
d.close();print('읽음',len(S),'저장',len(R),'뺌',dict(drop))
