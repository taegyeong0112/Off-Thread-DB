# 해커뉴스 글타래 → 출처별 DB 두 개 (학교·청소년 / 자율주행·운전)
import os,sys,json,glob,re,html,collections,csv
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from who2 import who2
cut=lambda t,n:(t,0) if len(t)<=n else (t[:n].rsplit(' ',1)[0],1)
def cl(t):
    t=re.sub(r'<pre>.*?</pre>',' [코드] ',t or '',flags=re.S)
    t=re.sub(r'<p>',' ',t);t=re.sub(r'<a [^>]*>.*?</a>',' [link] ',t,flags=re.S)
    return re.sub(r'@\w[\w.-]+','@[name]',clean(t,True))
# 인용한 줄(> 로 시작)은 남의 말이라 신분 판정에서 뺀다
noq=lambda t:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'(?:^|<p>)\s*(?:<i>)?\s*&gt;.*?(?=<p>|$)',' ',t or '',flags=re.S))))
I={}
for f in sorted(glob.glob('/tmp/hn/items_*.jsonl')):
    for l in open(f):
        r=json.loads(l);I.setdefault(r['id'],r)
CAR={'자율주행차','운전 중 휴대폰'}
ST={i:r for i,r in I.items() if r['type']==1}
KID=collections.defaultdict(list)
for i,r in I.items():
    if r['type']==2 and r['root'] in ST:KID[r['root']].append(r)
known=collections.defaultdict(list)
for f in glob.glob('/tmp/hn/stu_*.jsonl'):
    for l in open(f):
        r=json.loads(l);g=who2(noq(r['text']))
        if g[0]=='학생':known[r['by'],r['time'][:4]].append((r['id'],g))
for v in KID.values():
    for r in v:
        r['g']=who2(noq(r['text']))
        if r['g'][0]=='비학생':known[r['by'],r['time'][:4]].append((r['id'],r['g']))
        elif '함께' in r['g'][1]:known[r['by'],r['time'][:4]].append((r['id'],('섞임',)))
def grp(r,g):
    if g[0]!='미상' or '함께' in g[1]:return g
    k=known.get((r['by'],r['time'][:4]),[]);s={x[1][0] for x in k}
    if len(s)==1 and '섞임' not in s:return k[0][1][0],'같은 글쓴이가 같은 해 다른 글에서 밝힘: '+k[0][1][1].split(': ',1)[-1],'중간',k[0][1][3]
    if len(s)>1 or '섞임' in s:return '미상','같은 글쓴이의 다른 글에서 학생과 다른 신분이 함께 나옴',None,None
    return g
def make(no,f,sid,name,sel):
    d=DB(f,(sid,name,'https://news.ycombinator.com (공식 API: https://github.com/HackerNews/API, 받은 사본: https://huggingface.co/datasets/open-index/hacker-news)','사본은 ODC-By 1.0. 댓글의 저작권은 쓴 사람에게 있음','확인 필요. 원문을 공개 레포에 올리지 말 것','2026-12-31',
     '글쓴이가 글에서 스스로 밝힌 신분 → 같은 글쓴이가 같은 해에 쓴 다른 글. 없으면 미상.','제목이 주제에 맞고 댓글이 3개 이상인 글타래 전체. 지워지거나 숨겨진 글은 뺌. contexts의 n_votes는 글 점수(댓글 점수는 원자료에 없고, 2023년과 2026년 글 점수는 원자료 갱신이 늦어 실제보다 낮을 수 있음), category는 제목으로 찾은 주제. 2026-08-23까지. 이용자는 주로 미국 IT 직군이라 전체 여론을 대표하지 않음.'),no)
    ids={};bad=dr=0;m={}
    for s in sorted((x for x in ST.values() if sel(x)),key=lambda x:x['id']):
        ti=clean(s['title']);b=cl(s['text'])
        if BAD.search(ti):continue
        K=sorted(KID[s['id']],key=lambda x:x['id'])
        if len(K)<3:continue
        cx=d.ctx('question' if b else 'news_link',ti,cut(b,2500)[0] or None,', '.join(s['k']),int(s['time'][:4]),s['score'],None,len(K))
        def add(r,kind,t,g):
            u=ids.setdefault(r['by'],no*10_000_000+len(ids)+1);z,tr=cut(t,2500)
            i=d.post(context_id=cx,kind=kind,grp=g[0],grp_basis=g[1],grp_confidence=g[2],who=g[3],author_no=u,year=int(r['time'][:4]),text=z,truncated=tr);m[r['id']]=i;return i
        if len(b.split())>=12 and not BAD.search(b):
            i=add(s,'question',b,grp(s,who2(noq(s['text']))));d.c.execute('insert into post_votes values(?,?,?)',(i,'score',s['score']))
        for r in K:
            t=cl(r['text'])
            if len(t)<2:continue
            if BAD.search(t):bad+=1;continue
            i=add(r,'comment',t,grp(r,r['g']))
            if r['parent']==s['id']:
                d.link(i,'comments_on',m.get(s['id']),None,'원자료의 parent')
            else:
                if r['parent'] not in m:dr+=1
                d.link(i,'replies_to',m.get(r['parent']),None,'원자료의 parent' if r['parent'] in m else '원자료의 parent (윗글은 빠짐)')
    print('뺀 글',bad,'윗글 없음',dr);d.close()
make(67,'해커뉴스_학교·청소년·AI','hn_school','Hacker News 댓글: 학교·청소년 SNS·학교 AI 등 (2018~2026)',lambda s:not set(s['k'])<=CAR)
make(68,'해커뉴스_자율주행·운전','hn_cars','Hacker News 댓글: 자율주행차·운전 중 휴대폰 (2018~2026)',lambda s:set(s['k'])<=CAR)
