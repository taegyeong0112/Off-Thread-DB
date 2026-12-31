import os,sys,re,html,json,collections
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from who2 import who2;from names1 import scrub;from topics import T
sq=lambda x:re.sub(r'\s+',' ',html.unescape(x or '')).strip()
ROLE=re.compile(r"\b(parents?|mother|father|mom|dad|grandparent|grandmother|teacher|educator|professor|librarian|principal|superintendent|counselor|social worker|nurse|physician|doctor|attorney|retired|student)\b",re.I)
def role(f):  # 소속·이름 칸에 스스로 적은 신분
    m=ROLE.search(f or '')
    if not m or re.search(r'Association|Council|Coalition|Union|Teachers? (?:of|for)|Parents? (?:for|of|Rights|Defending|Teacher)|Alliance|League|Federation|Student (?:Government|Union|Assoc)|for ',f):return None
    r=m[0].lower().rstrip('s');return ('학생' if r=='student' else '비학생'),r
if sys.argv[1]=='th':
    R=[]
    for p in '1234':R+=re.findall(r'commentid=(\d+)">(.*?)</a>\s*</td>\s*<td[^>]*>(.*?)</td>',open(f'/tmp/w/th/p{p}.html',errors='ignore').read(),re.S)
    R=sorted({int(a):(b,c) for a,b,c in R}.items());print(len(R))
    d=DB('학교책의견_버지니아타운홀',('va_townhall_1881','버지니아 규제 타운홀: 성적 내용이 있는 학교 교재를 학부모에게 알리는 지침 공개 의견 (2022)','https://townhall.virginia.gov/L/Comments.cfm?GdocForumID=1881','주 정부 공개 게시판. 이용 조건 표시 없음(게시판 안내: 의견은 누구나 볼 수 있음)','확인 필요','2026-12-31','이름 칸이나 제목에 스스로 적은 신분만 사용, 나머지는 미상','의견의 제목만 있음(truncated=1). 받은 날 사이트의 본문 페이지가 오류를 내서 본문은 받지 못함. 이름은 지움. 제목이 똑같은 의견은 합치고 same_text_count에 횟수를 적음.'),50)
    cx=d.ctx('regulation','Model Policies Concerning Instructional Materials with Sexually Explicit Content (Virginia, SB 656)','학교가 성적 내용이 있는 교재를 쓸 때 학부모에게 미리 알리고, 원하면 다른 교재를 주도록 하는 지침안. 의견 접수 2022-07-04~08-03','금서',2022,nc=len(R))
    tx,hit=scrub([clean(sq(b),True) for _,(b,_) in R]);print(hit.most_common(60));seen={}
    for n,((i,(b,c)),x) in enumerate(zip(R,tx),1):
        c=sq(re.sub('<[^>]+>','',c));w=who2(x)
        if w[0]=='미상':
            r=role(c)
            if r:w=(r[0],'이름 칸에 스스로 적은 신분: '+r[1],'중간',r[1])
        if not x or BAD.search(x):continue
        k=(re.sub(r'\W+',' ',x.lower()).strip(),w[0],w[3])
        if k in seen:d.c.execute('update posts set same_text_count=same_text_count+1 where id=?',(seen[k],));continue
        seen[k]=d.post(context_id=cx,kind='comment_title',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],year=2022,text=x,truncated=1,position=n)
    d.close()
else:
    M=json.load(open('/tmp/w/hs/list.json'));B=collections.OrderedDict();nf=0
    TT=re.compile(r'phone|handheld|hands-free|distracted|autonomous|automated driving|driverless|social media|minor|artificial intelligence|student|school|teen|learner|under 18|online|internet|children|bicycl|scooter',re.I)
    for y,i,s in sorted(M,key=lambda m:int(m[1])):
        f=f'/tmp/w/hs/{i}.html'
        if not os.path.exists(f):continue
        nf+=1;x=open(f,errors='ignore').read();dt=re.search(r'(\d\d)/(\d\d)/(\d{4})',s);yr=int(dt[3]) if dt else y
        parts=re.split(r'<h5><span class="heavyLabel">',x)[1:]
        for p in parts:
            bt=sq(p.split('</span>')[0])
            if 'Education' not in s and not TT.search(bt):continue
            for c in re.split(r'<div class="card-header cardHighlight">',p)[1:]:
                hd,_,bd=c.partition('commentPoint')
                g=lambda k:sq((re.search(k+r':</span>\s*<span class="infoText">(.*?)</span>',hd,re.S) or [0,''])[1])
                t=re.sub(r'^[^>]*>\s*</i>','',bd).split('</p>')[0];t=re.sub(r'<a\b[^>]*>.*?(?:</a>|$)|<[^>]*>',' ',t,flags=re.S)
                B.setdefault((yr,bt.split(' - ')[0].strip()),[bt,[]])[1].append((g('Last Name'),g('Organization'),g('Locality'),clean(t,True)))
    print('회의',nf,'법안',len(B))
    it=[(k,v[0],c) for k,v in B.items() for c in v[1]]
    tx,hit=scrub([c[3] for _,_,c in it]);print(len(it),len(hit),hit.most_common(100))
    d=DB('법안의견_버지니아하원',('va_hodspeak','버지니아주 하원 의견 게시판(HOD Speak): 교육·교통·기술 법안 주민 의견 (2020~2026)','https://hodspeak.house.virginia.gov','주 의회 공개 게시판. 이용 조건 표시 없음(의견의 저작권은 쓴 사람에게 있을 수 있음)','확인 필요','2026-12-31','글에서 스스로 밝힌 신분 → 소속 칸에 스스로 적은 신분. 둘 다 없으면 미상. 소속 단체를 적고 단체 입장으로 쓴 글은 kind=org_comment, 미상','교육 위원회 회의의 법안은 모두, 교통·기술 위원회는 휴대폰·자율주행·SNS·학생 관련 제목의 법안만. 이름과 지역은 지움. 같은 법안의 회의 여러 번에 낸 의견을 한 맥락에 모음. 같은 사람 여부는 성·지역·소속이 같은지로 추정. 의견 순서는 게시판에 나온 순서.'),51)
    A={};cx={};seen={};cnt=collections.Counter()
    for (k,bt,(ln,org,loc,_)),x in zip(it,tx):
        if len(ln)>3:x=re.sub(rf"\b{re.escape(ln)}(?=\b|'s)",'[name]',x)
        if len(x.split())<3 or BAD.search(x):cnt['짧음·부적절']+=1;continue
        q=(k,re.sub(r'\W+',' ',x.lower())[:4000])
        me=(ln.lower(),loc.lower())
        if q in seen:
            i0,P=seen[q];cnt['같은 글']+=1
            if me not in P:P.add(me);d.c.execute('update posts set same_text_count=same_text_count+1 where id=?',(i0,))
            continue
        if k not in cx:
            tp=[a for a,r in T.items() if r.search(bt)]
            if re.search(r'librar|sexually explicit|instructional material',bt,re.I):tp.append('금서')
            if re.search(r'virtual|online|in-person instruction|in-person learning',bt,re.I) and '온라인 수업' not in tp:tp.append('온라인 수업')
            if re.search(r'handheld|hands-free|communications? device',bt,re.I) and '운전 중 휴대폰' not in tp:tp.append('운전 중 휴대폰')
            cx[k]=d.ctx('bill',bt,None,', '.join(dict.fromkeys(tp)) or None,k[0],nc=len(B[k][1]))
        w=who2(x);kind='comment';r=role(org)
        self_=not org or re.fullmatch(r'\W*(?:self|myself|n/?a|none|individual|citizen|private citizen|resident|voter|constituent|no)\W*',org,re.I)
        if not self_ and not r and (re.search(r'\bon behalf of\b|\bour (?:members|organization|association|coalition)\b|\bwe represent\b',x,re.I) or len(org)>5 and org.lower() in x.lower() and re.search(r'\b(?:supports?|opposes?|urges?|we)\b',x)):
            kind='org_comment';w=('미상','단체 명의 글',None,'단체')
        elif w[0]=='미상' and '함께' not in w[1] and r:w=(r[0],'소속 칸에 스스로 적은 신분: '+r[1],'중간',r[1])
        a=A.setdefault((ln.lower(),loc.lower(),org.lower()),510_000_001+len(A)) if ln else None
        seen[q]=(d.post(context_id=cx[k],kind=kind,grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],author_no=a,year=k[0],text=x),{me})
    print(dict(cnt));d.close()
