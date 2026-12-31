import os,sys,re,collections,json
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
import pdfplumber
from common import *;from who2 import who2;from names1 import scrub;from topics import T
W='/tmp/w/dl/'
def cat(t):
    k=[k for k,r in T.items() if r.search(t)];return ', '.join(k) or None
def lines(f):
    p=pdfplumber.open(W+f+'.pdf')
    for n,pg in enumerate(p.pages):
        prev=None
        for l in pg.extract_text_lines():
            yield n,(None if prev is None else l['top']-prev),l['text'],l['x1'];prev=l['bottom']
def group_gap(f,hdr,thr,wide):
    out=[];cur=[];last=None
    for n,g,t,x1 in lines(f):
        if hdr.search(t):last_hdr=True;hd=1;continue
        if g is None or (cur and last and last[0]!=n):
            lt=last[1] if last else '';new=not(cur and ((last[2]>wide and not re.search(r'[.!?”"]$',lt)) or re.match(r'[a-z(,]',t)))
        else:new=g>thr
        if new and cur:out.append(' '.join(cur));cur=[]
        cur.append(t);last=(n,t,x1)
    if cur:out.append(' '.join(cur))
    return out
which=sys.argv[1]
def cells(f,hdr):
    out=[]
    for pg in pdfplumber.open(W+f+'.pdf').pages:
        L=[]
        tb=pg.find_tables();top=min([t.bbox[1] for t in tb],default=9999)
        head=[l['text'] for l in pg.extract_text_lines() if l['bottom']<=top and not hdr.search(l['text'])]
        rows=[(t.bbox[1],' '.join(c for c in r if c)) for t in tb for r in t.extract()]
        between=[(l['top'],'##'+l['text']) for l in pg.extract_text_lines() if l['bottom']>top and not any(t.bbox[1]-1<=l['top']<=t.bbox[3]+1 for t in tb)]
        seq=[(0,'##'+h) for h in head]+sorted(rows+between,key=lambda z:z[0])
        first=True
        for _,x in seq:
            x=x.strip()
            if not x:continue
            if first and out and not x.startswith('##') and not out[-1].startswith('##'):
                last=out[-1].split('\n')[-1]
                if re.match(r'[a-z(,]',x) or (len(last)>75 and not re.search(r'[.!?”")]$',last)):out[-1]+=' '+x;first=False;continue
            if 'District of Columbia Public Schools | August' in x:continue
            if x.startswith('##') and out and out[-1].startswith('##') and not re.search('Question #|Comments$',x+'\n'+out[-1],re.M):out[-1]+=' '+x[2:];continue
            if x.startswith('##') and first and out and re.match(r'##[a-z(,]',x):out[-1]+=' '+x[2:];first=False;continue
            first=False;out.append(x)
    return out
NOANS=re.compile(r'^\W*(?:n/?a|none|no|nothing|yes|not applicable|same|see above|unsure|not sure|idk|\W)*\W*$',re.I)
if which=='sey':
    t=open(W+'sey.txt').read();t=re.sub(r'\n?\d+ / 240\n@@\nSummer 2020 School Community Survey-Parents(?:\n# RESPONSES DATE)?','',t)
    d=DB('학부모설문_원격수업_시모어',('seymour_parents','코네티컷주 시모어 교육청 학부모 설문의 주관식 답 (2020년 여름)','https://www.seymourschools.org/uploaded/files/District/COVID/BOE_Parent_Survey_with_open_ended_responses.pdf','교육청 공개 문서. 이용 조건 표시 없음','확인 필요','2026-12-31','학부모만 답한 설문이라 모두 비학생(학부모)','응답자 732명. 질문마다 답이 최신순으로 실려 있어 position은 오래된 것부터 다시 매김. author_no는 답한 시각(분)이 같으면 같은 사람으로 본 추정. "none", "n/a"처럼 내용이 없는 답은 뺌.'),46)
    qs=re.split(r'\n(?=Q\d+ )',t);au={};tot=0
    items=[]
    for q in qs:
        m=re.match(r'(Q\d+) (.*?)\nAnswered: (\d+)',q,re.S)
        if not m or m[1] not in('Q16','Q19','Q23','Q24','Q42','Q43','Q44') :continue
        body=q[m.end():];r=[];exp=1;cur=None
        for l in body.split('\n'):
            z=re.match(rf'{exp} (.*)$',l);dt=re.search(r' ?(\d+/\d+/2020 \d+:\d+ [AP]M)$',l)
            if z and dt and dt.start()>=len(str(exp)):cur=[l[len(str(exp)):dt.start()].strip(),dt[1]];r.append(cur);exp+=1
            elif cur is not None and l.strip() and not re.match(r'(#|Skipped|Answered)',l):cur[0]+=' '+l
        ti=re.sub(r'\s+',' ',m[2]);print(m[1],ti,int(m[3]),len(r));items+=[(m[1],ti,x,dd,len(r)) for x,dd in r[::-1]]
    tx,hit=scrub([clean(i[2],True) for i in items]);print(hit.most_common(400))
    seen={};cx={}
    for (q,ti,_,dd,nn),x in zip(items,tx):
        if NOANS.match(x) or len(x)<4 or BAD.search(x):continue
        if q not in cx:cx[q]=d.ctx('survey_question',ti+(' (답이 "예"인 사람의 설명)' if q=='Q16' else ''),'2020년 봄 코로나로 원격수업을 한 뒤 학부모에게 물은 설문. 학년은 유치원부터 고등학교까지 섞여 있음',"온라인 수업",2020,nc=nn)
        k=(q,x.lower())
        if k in seen:d.c.execute('update posts set same_text_count=same_text_count+1 where id=?',(seen[k],));continue
        a=au.setdefault(dd,460_000_001+len(au))
        seen[k]=d.post(context_id=cx[q],kind='survey_answer',grp='비학생',grp_basis='학부모만 답한 설문',grp_confidence='높음',who='parent',author_no=a,year=2020,text=x)
    d.close()
if which=='reop':
    H=re.compile(r'^School Reopening- Parent Survey Final');g=cells('reop',H)
    d=DB('학부모설문_등교재개_뉴햄프셔',('nh_reopen_parents','뉴햄프셔주 교육청 등교 재개 학부모 설문의 주관식 답 (2020년 7월)','https://resources.finalsite.net/images/v1762424177/aiiywy9w7oevy95jl8x3/School_Reopening_Parent_Survey_Final_Results_070820.pdf','교육청 공개 문서. 이용 조건 표시 없음','확인 필요','2026-12-31','학부모만 답한 설문이라 모두 비학생(학부모)','응답 1,814건. 문서에 질문 문구가 없고 번호만 있음. 쪽이 바뀌는 곳에서 두 답이 붙거나 한 답이 나뉜 경우가 일부 있을 수 있음. 답한 사람을 구별할 정보가 없어 author_no는 비어 있음. 4단어 미만인 답은 뺌.'),47)
    q=None;it=[]
    print([x for x in g if x.startswith('##')])
    for x in g:
        x=x.lstrip('#')
        m=re.match(r'Question #(\d+)[^R]*(Other )?Responses',x)
        if m:q=m[1]+(' (기타 의견)' if 'Other' in x[:40] else '');rest=x[re.match(r'Question #\d+ ?\W*(?:Other )?Responses',x).end():].strip();x=rest
        if x and q:it.append((q,x))
    tx,hit=scrub([clean(x,True) for _,x in it]);print(len(it),hit.most_common(300))
    cx={};seen={}
    for (q,_),x in zip(it,tx):
        if len(x.split())<4 or NOANS.match(x) or BAD.search(x):continue
        if q not in cx:cx[q]=d.ctx('survey_question',f'School Reopening Parent Survey, Question #{q}','질문 문구는 원문에 없음. 2020년 가을 등교 재개(마스크, 원격수업, 급식, 통학 등)에 대한 학부모 설문','온라인 수업, 등교 재개',2020)
        k=(q,x.lower())
        if k in seen:d.c.execute('update posts set same_text_count=same_text_count+1 where id=?',(seen[k],));continue
        seen[k]=d.post(context_id=cx[q],kind='survey_answer',grp='비학생',grp_basis='학부모만 답한 설문',grp_confidence='높음',who='parent',year=2020,text=x)
    d.close()
if which=='ful':
    t=re.sub(r'\n@@\n','\n',open(W+'ful.txt').read());b=re.split(r'\nComment \d+:\s*\n?',t)[1:]
    d=DB('등교수업의견_풀러턴',('fullerton_dl','캘리포니아주 풀러턴 교육청 원격수업 전환 공개 의견 (2020년 12월)','https://resources.finalsite.net/images/v1752066605/fullertonsdorg/d2ydx9ooskbyo10heytx/publiccommentsdistancelearning121520201.pdf','교육청 공개 문서. 이용 조건 표시 없음','확인 필요','2026-12-31','글과 서명 줄에 스스로 적은 신분. 없으면 미상','대부분 대면수업을 계속하자는 의견이라 한쪽으로 치우쳐 있음. 비슷한 양식을 쓴 글이 섞여 있음. 서명은 지움.'),48)
    cx=d.ctx('board_meeting','Should Fullerton School District schools move from in-person to distance learning? (public comments, December 15, 2020 board meeting)','교육위원회 회의 전에 받은 의견. 등교와 원격수업 중 선택하던 상황에서 전면 원격 전환 요구에 대한 의견','온라인 수업',2020,nc=len(b))
    # 서명 줄 처리
    it=[]
    for x in b:
        L=[l for l in x.strip().split('\n') if l.strip()];sig=[]
        while len(L)>1 and len(L[-1].split())<=7 and not re.search(r'[.!?]$',L[-1]) and len(sig)<4:sig.insert(0,L.pop())
        it.append((clean(' '.join(L),True),' '.join(sig)))
    tx,hit=scrub([x for x,_ in it]);print(hit.most_common(200));seen={}
    for n,((_,sig),x) in enumerate(zip(it,tx)):
        w=who2(x)
        if w[0]=='미상' and '함께' not in w[1]:
            sig=sig or (re.search(r'(?:A concerned|Sincerely|Partner).{0,120}$',x) or [''])[0];m=re.search(r'\b(teacher|parent|nurse|pastor|principal|mother|father|mom|dad|psychologist)\b',sig,re.I)
            if m:w=('비학생','서명 줄에 적힌 신분: '+m[0],'높음',m[0].lower())
        org=bool(re.search(r'Association|NOCUT|Union',sig))
        if org:w=('미상','단체 명의 글',None,'단체')
        k=x.lower()[:3000]
        if k in seen:d.c.execute('update posts set same_text_count=same_text_count+1 where id=?',(seen[k],));continue
        seen[k]=d.post(context_id=cx,kind='org_comment' if org else 'comment',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],author_no=480_000_001+n,year=2020,text=x);print(w[0],w[3],'|',re.sub('[A-Z]',"X",sig)[:60],'|',x[-90:])
    d.close()
if which=='dc':
    H=re.compile(r'^DCPS Graduation Policy and Regulations Public Feedback');g=cells('dc',H)
    i=next(k for k,x in enumerate(g) if 'Policy Comments' in x);print([x for x in g if x.startswith('##')]);g=g[i:]
    d=DB('졸업요건의견_워싱턴DC',('dcps_policy','워싱턴DC 공립학교 졸업·성적·출석·봉사 시간 규정 공개 의견 (2018)','https://dcps.dc.gov/sites/default/files/dc/sites/dcps/page_content/attachments/All%20Public%20Comments%20on%20DCPS%20Policies%20%E2%80%93%20Summer%202018.pdf','교육청 공개 문서. 이용 조건 표시 없음','확인 필요','2026-12-31','글에서 스스로 밝힌 신분만 사용, 나머지는 미상','글쓴이 정보가 없어 author_no는 비어 있음. 서로 답글처럼 이어지는 의견이 있지만 답글 표시는 원문에 없음. 여러 주제가 한 맥락에 섞여 있어 주제는 본문 단어로 찾아야 함.'),49)
    cx={}
    tx,hit=scrub([clean(x,True) for x in g]);print(len(g),hit.most_common(200));sec='policy'
    for x in tx:
        x=x.lstrip('#').strip()
        if x.startswith('Policy Comments'):x=x[15:].strip()
        if x.startswith('Regulation Comments'):sec='regulation';x=x[19:].strip()
        if len(x.split())<4 or BAD.search(x) or (len(x)<90 and re.match(r'(?:[IVX]+|[A-Z]|\d+)\. [A-Z]|(?:Section|General Feedback)\b',x) and not re.search(r'[.!?]$',x)):print('뺌',x[:80]);continue
        if sec not in cx:cx[sec]=d.ctx('regulation',{'policy':'DCPS draft policies: attendance, student promotion, secondary grading, graduation (including 100 hours of community service)','regulation':'DCPS draft regulations: attendance, promotion, grading, graduation requirements'}[sec],'2018년 6월 22일~7월 22일 온라인과 공청회 두 번으로 받은 의견','봉사활동 의무, 출석, 성적, 유급·진급',2018)
        w=who2(x);d.post(context_id=cx[sec],kind='comment',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],year=2018,text=x)
    d.close()
