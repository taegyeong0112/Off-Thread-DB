# Stack Exchange 덤프 → 출처별 DB. 사용: python3 se.py <site> <번호>
import os,sys,re,html,collections,sqlite3,csv
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from xml.etree.ElementTree import iterparse
from common import *;from who2 import who2;from topics import T
s,no=sys.argv[1],int(sys.argv[2]);D=f'/tmp/w/se/{s}/'
CFG={
'parenting':('육아질문답변_parenting','Parenting Stack Exchange 육아 질문답변',set('teen pre-teen middle-childhood primary-schooler school education screen-time video-games television computer internet homework bullying social-media cell-phone technology teacher homeschooling clothes drugs alcohol smoking money sports activities music grades religion gender lgbtq privacy violence dating sex motivation chores gifted math books reading rules friends abuse trust lying safety-online online online-safety mobile-phone smartphones games pocket-money college high-school after-school'.split())),
'matheducators':('수학교사질문답변_matheducators','Mathematics Educators Stack Exchange 수학 교육자 질문답변',set('secondary-education homework online-instruction technology-in-education grading assessment exams student-motivation middle-school primary-education calculators academic-dishonesty cheating general-pedagogy classroom-management'.split())),
'cseducators':('컴퓨터교사질문답변_cseducators','Computer Science Educators Stack Exchange 컴퓨터 교육자 질문답변',set('secondary-education homework student-motivation grading exams assessment artificial-intelligence cheating plagiarism academic-honesty classroom-management k-12 primary-school remote-learning online-learning ethics'.split())),
'academia':('대학질문답변_academia','Academia Stack Exchange 대학 구성원 질문답변',set('cheating online-learning homework exams grades grading artificial-intelligence attendance disability tuition extracurricular teaching classroom lecture-teaching-method generative-ai chatgpt large-language-models accommodations'.split()))}
f,name,TG=CFG[s]
sp=lambda t:re.sub(r'</(?:p|li|h\d|div)>','\\g<0> ',t or '')
AT=re.compile(r'(?<![\w.])@\s?[^\s,:;.!?()]+(?: [A-Z][\w.]+)?')
def cl(t):
    t=re.sub(r'<pre>.*?</pre>',' [코드] ',sp(t),flags=re.S);return clean(AT.sub('@[name]',t),True)
def nq(t):return re.sub(r'<blockquote>.*?</blockquote>',' ',t or '',flags=re.S)
def who(t):return who2(t,s!='parenting')
def rows(x):
    for _,e in iterparse(D+x):
        if e.tag=='row':yield dict(e.attrib)
        e.clear()
Q={};A=[]
for r in rows('Posts.xml'):
    if r['PostTypeId']=='1':
        tg=set(re.findall(r'[^<>|]+',r.get('Tags') or ''));ti=r['Title']
        top=[k for k,v in T.items() if v.search(ti)] 
        if s in('parenting','matheducators','cseducators'):top+=[k for k,v in T.items() if k!='숙제' and v.search(re.sub('<[^>]+>',' ',r['Body']))]
        if tg&TG or top:r['tg']=tg;Q[r['Id']]=r
    elif r['PostTypeId']=='2':A.append(r)
A=[a for a in A if a.get('ParentId') in Q];keep=set(Q)|{a['Id'] for a in A}
C=collections.defaultdict(list)
for r in rows('Comments.xml'):
    if r['PostId'] in keep:C[r['PostId']].append(r)
ab={}
for r in rows('Users.xml'):
    if r.get('AboutMe'):ab[r['Id']]=r['AboutMe']
print(s,'질문',len(Q),'답',len(A),'댓글',sum(map(len,C.values())),flush=True)
au=lambda r:r.get('OwnerUserId') or r.get('UserId') or 'x:'+(r.get('OwnerDisplayName') or r.get('UserDisplayName') or '?'+r['Id'])
allr=list(Q.values())+A+[c for v in C.values() for c in v]
known=collections.defaultdict(list)  # 글쓴이 → (연도, 판정)
for r in allr:
    r['g']=who(re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',nq(r.get('Body') or r.get('Text'))))));r['y']=int(r['CreationDate'][:4])
    if r['g'][0]!='미상' or '함께' in r['g'][1]:known[au(r)].append((r['CreationDate'],r['g']))
pf={}
for u in {au(r) for r in allr}:
    if u in ab:pf[u]=who(re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',ab[u]))))
def grp(r):
    g=r['g']
    if g[0]!='미상' or '함께' in g[1]:return g
    k=known.get(au(r),[]);d=r['CreationDate']
    near=[x for x in k if x[0][:4]==d[:4]]
    if near:
        gs={x[1][0] for x in near}
        if len(gs)==1 and '미상' not in gs:return near[0][1][0],'같은 글쓴이가 같은 해 다른 글에서 밝힘: '+near[0][1][1].split(': ',1)[-1],'중간',near[0][1][3]
        return '미상','같은 글쓴이의 다른 글에서 학생과 다른 신분이 함께 나옴',None,None
    past=[x for x in k if x[0]<d]
    if past and {x[1][0] for x in past}=={'비학생'}:return '비학생','같은 글쓴이가 전에 쓴 글에서 밝힘: '+past[-1][1][1].split(': ',1)[-1],'중간',past[-1][1][3]
    p=pf.get(au(r))
    if p and p[0]=='비학생' and not any(x[1][0]!='비학생' for x in k):return '비학생','프로필 소개에서 밝힘(글 쓴 때와 다를 수 있음): '+p[1].split(': ',1)[-1],'낮음',p[3]
    return '미상','신분을 밝히지 않음',None,None
d=DB(f,('se_'+s,name+' (2026-03-31까지)',f'https://{s}.stackexchange.com','CC BY-SA (글마다 2.5/3.0/4.0). 공개할 때 원글 주소와 글쓴이 표시 필요, 파생 자료도 같은 조건','예(같은 조건으로 공개할 때)','2026-12-31',
 '글쓴이가 글에서 스스로 밝힌 신분 → 같은 글쓴이의 다른 글 → 프로필 소개 순서로 확인. 없으면 미상. 학생에는 대학원생도 들어감(who 참고)',
 f'받은 곳: huggingface.co/datasets/flymin/stackexchange_20260331 (공식 덤프 사본). 학생 생활·교육 관련 태그나 주제가 있는 질문의 묶음 전체(질문·답·댓글). contexts의 n_votes는 질문 점수(추천-비추천), 글마다의 점수는 추가 표 post_votes. 원글 번호는 개인정보 규칙 때문에 DB에 없고 원글번호_{f}.csv에 따로 둠. 연도는 글을 쓴 해, 본문은 마지막으로 고친 내용.'),no)
d.c.execute('create table post_votes(post_id integer references posts,metric text,n integer)')
mp={};ids={};bad=collections.Counter();out=[]
def add(r,cx,kind,t):
    if not t:return
    if BAD.search(t):bad[kind]+=1;return
    g=grp(r);u=ids.setdefault(au(r),no*10_000_000+len(ids)+1)
    i=d.post(context_id=cx,kind=kind,grp=g[0],grp_basis=g[1],grp_confidence=g[2],who=g[3],author_no=u,year=r['y'],text=t)
    d.c.execute('insert into post_votes values(?,?,?)',(i,'score',int(r.get('Score') or 0)));mp[(kind=='comment',r['Id'])]=i;out.append((i,kind,r['Id'],r.get('ContentLicense')));return i
by=collections.defaultdict(list)
for a in A:by[a['ParentId']].append(a)
norm=lambda x:re.sub(r'\W','',x or '').lower()
nm={}
for r in rows('Users.xml'):nm[r['Id']]=norm(r.get('DisplayName'))
for q in sorted(Q.values(),key=lambda r:r['CreationDate']):
    ti,b=clean(q['Title']),cl(q['Body'])
    if BAD.search(ti+' '+b):bad['question(묶음째)']+=1;continue
    cx=d.ctx('question',ti,b,', '.join(sorted(q['tg'])),q['y'],int(q.get('Score') or 0),int(q.get('ViewCount') or 0),int(q.get('AnswerCount') or 0))
    its=[(q['CreationDate'],0,q,None)]+[(a['CreationDate'],1,a,q) for a in by[q['Id']]]
    for p in [q]+by[q['Id']]:its+=[(c['CreationDate'],2,c,p) for c in C[p['Id']]]
    its.sort(key=lambda x:(x[0],x[1]))
    for _,k,r,p in its:
        i=add(r,cx,('question','answer','comment')[k],b if k==0 else cl(r['Body']) if k==1 else cl(html.escape(r['Text'],False)))
        if not i or k==0:continue
        d.link(i,'answers' if k==1 else 'comments_on',mp.get((False,p['Id'])),None,'원자료의 묶음 정보')
        if k==2:
            m=re.match(r'@\s?([\w.-]+)',r['Text'])
            if m:
                n=norm(m[1]);z=[c for c in C[p['Id']] if c['CreationDate']<r['CreationDate'] and len(n)>2 and nm.get(c.get('UserId'),norm(c.get('UserDisplayName'))).startswith(n)]
                if z and (False or (True,z[-1]['Id']) in mp):d.link(i,'replies_to',mp[(True,z[-1]['Id'])],None,'@로 부른 사람이 같은 글에 남긴 바로 앞 댓글(추정)')
print('뺀 글(성적·자해·비하)',dict(bad));d.close()
with open(f'/tmp/out/원글번호_{f}.csv','w') as h:
    w=csv.writer(h);w.writerow(['post_id','kind','원글번호','이용조건']);w.writerows(out)
