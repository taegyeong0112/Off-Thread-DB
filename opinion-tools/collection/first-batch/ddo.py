import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *
import zipfile,json,random,collections
random.seed(2027);z=zipfile.ZipFile('/tmp/ddo/raw2.zip');U=json.load(z.open('raw/users.json'));D=json.load(z.open('raw/debates.json'))
yrs=lambda s:int(m[1]) if (m:=re.match(r'(\d+) Year',(s or '').title())) else 0
ag=lambda v:int(m[1]) if v and (m:=re.match(r'(\d{1,3})-year old',v.get('description')or'')) else None
AG={n:ag(v) for n,v in U.items()};HI=re.compile('Graduate|Bachelors|Post Doc')
names=sorted(set(U));random.shuffle(names);A={n:10_000_000+i for i,n in enumerate(names,1)}
def ano(n):
    if n not in A:A[n]=10_000_000+len(A)+1
    return A[n]
# 나이와 글 내용이 어긋나는 회원 찾기 (예전 fix.py와 같은 규칙)
I=r"\b(?:i am|i'm|im|i m) (?:currently |only |just )*"
YS=re.compile(I+r"(?:an? )?1[0-8] ?(?:years?|yrs?|yo)\b|"+I+r"an? (?:\w+ ){0,2}(?:(?:high|middle|elementary) ?school|\d+th grade) (?:student|kid|freshman|sophomore|junior|senior)|"+I+r"an? (?:high ?schooler|middle ?schooler|teen(?:ager)?|kid|child)\b|"+I+r"in (?:the )?(?:[5-9]th|1[0-2]th|middle school|high school|year \d)|\bas an? (?:\w+ )?(?:high|middle) ?school student,? i\b",re.I)
OS=re.compile(I+r"an? (?:\w+ )?(?:adult|parent|teacher|mother|father|grand(?:mother|father|parent))\b(?!')",re.I)
bad=set()
def see(n,t,at):
    if at is None:return
    if 13<=at<=18 and OS.search(t):bad.add(n)
    elif at>=25 and YS.search(re.sub(r'\bUS (students|kids|teens)','American',t)):bad.add(n)
def G(n,at):
    v=U.get(n)
    if at is None or v is None:return '미상','회원 소개에 나이가 없음',None,None,None
    if n in bad:return '미상','적은 나이와 글 내용이 어긋남',None,None,None
    if 13<=at<=18 and not HI.search(v['education']):return '학생','회원 소개의 나이로 계산해 글 쓴 때 만 13~18세','중간',None,'10대 회원 (만 13~18세)'
    if 25<=at<=85:return '비학생','회원 소개의 나이로 계산해 글 쓴 때 만 25세 이상','중간',at,'토론 사이트 회원'
    return '미상','나이가 만 19~24세이거나 범위 밖이라 학생인지 알 수 없음',None,None,None
yr=lambda d:int(m[1]) if (m:=re.search(r'(\d{4})$',d.get('start_date')or'')) else None
for d in D.values():
    y=yr(d)
    if not y:continue
    for c in d['comments']:
        a=AG.get(c['user_name'])
        if a:see(c['user_name'],c['comment_text'],a-min(2018-y,yrs(c['time'])))
    S={d['participant_1_position']:d['participant_1_name'],d['participant_2_position']:d['participant_2_name']}
    for r in d['rounds']:
        for s in r:
            n=S.get(s['side']);a=AG.get(n)
            if a and len(s['text'])<4000:see(n,s['text'],a-(2018-y))
for n,v in U.items():
    if AG[n]:
        for o in v['opinion_arguments']:see(n,o['opinion text'],AG[n]-yrs(v['last_online']))
print('나이·내용 불일치 회원',len(bad),flush=True)
URL='https://zenodo.org/records/13887286';L='원자료 CC BY-NC-SA 3.0(비상업), 이 배포본은 CC BY 4.0로 표시됨'
R='회원 소개의 나이로 글 쓴 때의 나이를 계산: 만 13~18세=학생, 25세 이상=비학생, 나머지=미상'
S0=lambda i,n,x:(i,n,URL,L,'아니오(원자료 기준)','2026-12-31',R,x)
T=DB('ddo_토론글',S0('ddo_debate','debate.org 토론 글 (2007~2017)','own_stance는 토론에서 맡은 쪽이라 본인 생각과 다를 수 있음. 한 글은 1,500자까지. 나이를 알 수 없는 상대의 글은 post_links.target_excerpt에 앞부분만.'),1)
C=DB('ddo_토론댓글',S0('ddo_comment','debate.org 토론 댓글 (2007~2017)','댓글창과 가장 비슷한 자료. own_stance는 그 토론에 투표하며 고른 쪽(vote_after_debate)이거나 토론자 본인이 맡은 쪽(debate_side).'),2)
def cut(t,n=1500):return (t,0) if len(t)<=n else (t[:n].rsplit(' ',1)[0],1)
def mask(t,ns):
    return ns.sub('[user]',t) if ns else t
for d in D.values():
    y=yr(d)
    if not y:continue
    p1,p2=d['participant_1_name'],d['participant_2_name'];side={p1:d['participant_1_position'],p2:d['participant_2_position']};S={v:k for k,v in side.items()}
    U1={p1,p2}|{c['user_name'] for c in d['comments']}
    q=sorted((re.escape(x) for x in U1 if x and len(x)>=4),key=len,reverse=True);ns=re.compile(r'@?(?<![A-Za-z0-9])(?:'+'|'.join(q)+r')(?![A-Za-z0-9])',re.I) if q else None
    title=mask(clean(d['title']),ns)
    if BAD.search(title):continue
    first=next((s['text'] for r in d['rounds'] for s in r if len(s['text'].split())>=10),'');body=cut(mask(clean(first),ns),700)[0]
    if BAD.search(body):body=None
    st={'Pro':'support','Con':'oppose'};V={}
    votes=collections.Counter()
    for v in d['votes']:
        for who,m in v['votes_map'].items():
            s='tie' if who=='Tied' else st.get(side.get(who))
            if not s:continue
            for k,mm in(('Agreed with before the debate','agree_before'),('Agreed with after the debate','agree_after'),('Made more convincing arguments','more_convincing')):
                if m.get(k):votes[mm,s]+=1
            if m.get('Agreed with after the debate'):V[v['user_name']]='neutral' if s=='tie' else s
    nw=int(re.sub(r'\D','',str(d.get('number_of_views')or'')) or 0) or None
    mk=lambda db:db.ctx('debate',title,body,d.get('category'),y,len(d['votes']),nw,len(d['comments']))
    def cv(db,c):db.c.executemany('insert into context_votes values(?,?,?,?)',[(c,a,b,n) for (a,b),n in votes.items()])
    ct=None;prev=None;pos=0
    for ri,r in enumerate(d['rounds'],1):
        for s in r:
            pos+=1;n=S.get(s['side']);t=mask(clean(s['text']),ns);a=AG.get(n);cur=None
            if len(t.split())>=20 and not BAD.search(t):
                g=G(n,a and a-(2018-y))
                if g[0]!='미상':
                    if ct is None:ct=mk(T);cv(T,ct)
                    x,tr=cut(t);cur=T.post(context_id=ct,position=pos,kind='debate_turn',grp=g[0],grp_basis=g[1],grp_confidence=g[2],age=g[3],who=g[4],author_no=ano(n),year=y,round=ri,own_stance=st.get(s['side']),own_stance_basis='debate_side',text=x,truncated=tr)
                    if prev and prev[2]!=n:T.link(cur,'rebuts',prev[0],None if prev[0] else prev[1],'토론 차례상 바로 앞 상대 글')
                prev=(cur,cut(t,400)[0],n)
    # 댓글은 최신순으로 저장돼 있어 뒤집어 오래된 순으로 처리
    cc=None;last={}
    for ci,c in enumerate(reversed(d['comments']),1):
        n=c['user_name'];raw=c['comment_text']
        low=raw.lower();tg=next(((last[k],k) for k in reversed(list(last)) if k!=n and len(k)>=4 and (low.lstrip().startswith(k.lower()) or '@'+k.lower() in low)),None)
        t=mask(clean(raw),ns)
        if len(t.split())<8 or BAD.search(t):continue
        a=AG.get(n);g=G(n,a and a-min(2018-y,yrs(c['time'])))
        if cc is None:cc=mk(C);cv(C,cc)
        o,b=(st.get(side[n]),'debate_side') if n in side else (V.get(n),'vote_after_debate' if n in V else None)
        x,tr=cut(t);i=C.post(context_id=cc,position=ci,kind='comment',grp=g[0],grp_basis=g[1],grp_confidence=g[2],age=g[3],who=g[4],author_no=ano(n),year=max(y,2018-yrs(c['time'])),own_stance=o,own_stance_basis=b,text=x,truncated=tr)
        if tg:C.link(i,'replies_to',tg[0],None,'댓글에서 상대 회원 이름을 부름')
        last.pop(n,None);last[n]=i
T.close();C.close()
O=DB('ddo_의견글',S0('ddo_opinion','debate.org 의견 글 (2007~2017)','질문에 단 짧은 의견. 원자료에 찬반 표시가 없어 own_stance는 비어 있음. 첫 문장(본인이 쓴 요약)은 segments의 headline. 연도 표시가 없음.'),3)
Q={};seen=set()
for n,v in U.items():
    a=AG[n];g=None
    for o in v['opinion_arguments']:
        raw=html.unescape(o['opinion text']);h=re.split(r'\s{2,}',raw.strip(),maxsplit=1);t=clean(raw);ti=clean(o['opinion title'])
        if len(t.split())<8 or BAD.search(t+' '+ti) or t[:120] in seen:continue
        seen.add(t[:120]);g=g or G(n,a and a-yrs(v['last_online']))
        k=o['opinion link']
        if k not in Q:Q[k]=O.ctx('question',ti)
        x,tr=cut(t);i=O.post(context_id=Q[k],kind='opinion',grp=g[0],grp_basis=g[1],grp_confidence=g[2],age=g[3],who=g[4],author_no=ano(n),text=x,truncated=tr)
        if len(h)>1 and 3<=len(h[0].split())<=25:O.seg(i,1,'headline',clean(h[0]),'글쓴이')
O.close()
P2=DB('ddo_설문투표',S0('ddo_poll','debate.org 설문 투표와 이유, 회원이 고른 쟁점별 입장 (2007~2017)','posts는 투표 이유를 쓴 것만. author_stances에는 회원이 직접 고른 48개 쟁점의 찬반과 이유 없는 투표도 담음. author_no가 다른 ddo 파일과 같음.'),4)
Q={};ST=[]
for n,v in U.items():
    a=AG[n];g=G(n,a and a-yrs(v['last_online']))
    if g[0]=='미상':continue
    for k,s in v['big_issues_dict'].items():
        if s in('Pro','Con','Und','N/O'):ST.append((ano(n),k,{'Pro':'support','Con':'oppose'}.get(s,'neutral' if s=='Und' else 'no_opinion'),'회원 소개에서 직접 고름'))
    for p in v['poll_votes']:
        ti=clean(p['vote title']);ch=clean(p['vote text']);e=clean(p['vote explanation'])
        if BAD.search(ti+' '+ch+' '+e) or not ch:continue
        ST.append((ano(n),ti[:200],ch[:120],'설문 투표'))
        if len(e.split())<6:continue
        k=p['vote link']
        if k not in Q:Q[k]=P2.ctx('poll',ti)
        lo=ch.lower();x,tr=cut(e)
        P2.post(context_id=Q[k],kind='poll_reason',grp=g[0],grp_basis=g[1],grp_confidence=g[2],age=g[3],who=g[4],author_no=ano(n),own_choice=ch[:200],own_stance='support' if re.match(r'(yes|pro|agree|support)\b',lo) else 'oppose' if re.match(r'(no|con|disagree|oppose|against)\b(?! idea| opinion)',lo) else None,own_stance_basis='poll_choice' if re.match(r'(yes|pro|agree|support|no|con|disagree|oppose|against)\b(?! idea| opinion)',lo) else None,text=x,truncated=tr)
P2.c.executemany('insert into author_stances values(?,?,?,?)',ST);print('회원 입장',len(ST),collections.Counter(s[3] for s in ST));P2.close()
