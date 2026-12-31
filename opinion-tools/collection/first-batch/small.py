import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *
import json,glob,collections,random
def cut(t,n):return (t,0) if len(t)<=n else (t[:n].rsplit(' ',1)[0],1)
def rd(f):
    import pandas as pd
    try:return pd.read_csv(f,low_memory=False)
    except UnicodeDecodeError:return pd.read_csv(f,low_memory=False,encoding='cp1252',encoding_errors='replace')
gl=lambda g:f'미국 {int(float(g))}학년' if g==g and str(g).replace('.','').isdigit() else '미국 중·고등학생'
SK=['The Face on Mars','"A Cowboy Who Rode the Waves"','Exploring Venus']
nk=lambda t:re.sub(r'[^a-z]','',str(t).lower())[:200]
def persuade():
    d=DB('학생글_persuade',('persuade2','PERSUADE 2.0 (미국 6~12학년 과제 글)','https://github.com/scrosseye/persuade_corpus_2.0','CC BY 4.0','예 (출처 표시)','2026-12-31','모두 미국 6~12학년 학생이 쓴 글','학습용 파일. segments에 사람이 표시한 주장(Position)·근거(Claim, Evidence)·반론(Counterclaim)·반박(Rebuttal)이 들어 있음.'),8);an=80_000_000
    p=rd('/tmp/persuade/train.csv');p=p[~p.prompt_name.isin(SK)];C={}
    for e,g in p.groupby('essay_id_comp',sort=True):
        r=g.iloc[0];t=clean(r.full_text)
        if BAD.search(t):continue
        if r.prompt_name not in C:C[r.prompt_name]=d.ctx('assignment',r.prompt_name,clean(r.assignment),'학교 과제')
        an+=1;x,tr=cut(t,6000);i=d.post(context_id=C[r.prompt_name],kind='essay',grp='학생',grp_basis='학교 과제로 쓴 글, 학년 표시 있음' if r.grade_level==r.grade_level else '학교 과제로 쓴 글',grp_confidence='높음',who=gl(r.grade_level),author_no=an,text=x,truncated=tr)
        q=0
        for a,b in zip(g.discourse_type,g.discourse_text):
            if a!='Unannotated':q+=1;d.seg(i,q,a,clean(b),'사람(원자료 주석)')
    d.close()
def asap():
    d=DB('학생글_asap',('asap2','ASAP 2.0 (미국 6~10학년 주 단위 시험 글)','https://github.com/scrosseye/asap_2.0','CC BY 4.0','예 (출처 표시)','2026-12-31','모두 미국 6~10학년 학생이 쓴 글','PERSUADE 학습용 파일과 겹치는 글은 뺌. 읽기 자료를 평가하는 과제 3개(화성의 얼굴, 카우보이, 금성)도 뺌.'),9);an=90_000_000;C={}
    have={nk(x) for x in rd('/tmp/persuade/train.csv').drop_duplicates('essay_id_comp').full_text};S=set();ov=0
    for f in sorted(glob.glob('/tmp/as/ASAP*.csv')):
        for r in rd(f).itertuples():
            t=clean(r.full_text);k=nk(r.full_text)
            if r.prompt_name in SK:continue
            if k in have:ov+=1;continue
            if k in S or BAD.search(t) or len(t.split())<30:continue
            S.add(k)
            if r.prompt_name not in C:C[r.prompt_name]=d.ctx('assignment',r.prompt_name,clean(r.assignment),'학교 시험')
            an+=1;x,tr=cut(t,6000);d.post(context_id=C[r.prompt_name],kind='essay',grp='학생',grp_basis='학교 시험으로 쓴 글, 학년 표시 있음',grp_confidence='높음',who=gl(r.grade_level),author_no=an,text=x,truncated=tr)
    print('PERSUADE와 겹침',ov);d.close()
def ellipse():
    d=DB('학생글_ellipse',('ellipse','ELLIPSE (미국 8~12학년 영어 학습자 글)','https://github.com/scrosseye/ellipse-corpus','CC BY 4.0','예 (출처 표시)','2026-12-31','모두 미국 8~12학년 영어 학습자가 쓴 글','44개 주제. 학교 생활 주제가 많음(주 4일 수업, 통금, 급식 메뉴 등). 원자료에 과제 이름만 있고 질문 전문은 없음.'),10);an=100_000_000;C={};S={nk(clean(x)) for x in rd('/tmp/persuade/train.csv').drop_duplicates('essay_id_comp').full_text}|{nk(clean(x)) for f in glob.glob('/tmp/as/ASAP*.csv') for x in rd(f).full_text}
    for f in('/home/user/scrosseye/ellipse-corpus/ELLIPSE_Final_github_train.csv','/tmp/el/ELLIPSE_Final_github_test.csv'):
        for r in rd(f).itertuples():
            t=clean(r.full_text);k=nk(t)
            if k in S or BAD.search(t) or len(t.split())<30:continue
            S.add(k)
            if r.prompt not in C:C[r.prompt]=d.ctx('assignment',r.prompt,None,'학교 시험')
            an+=1;x,tr=cut(t,6000);d.post(context_id=C[r.prompt],kind='essay',grp='학생',grp_basis='학교 시험으로 쓴 글, 학년 표시 있음',grp_confidence='높음',who=gl(r.grade),author_no=an,text=x,truncated=tr)
    d.close()
def ibm():
    d=DB('IBM논증',('ibm_arg30k','IBM Argument Quality 30k (71개 쟁점의 짧은 주장)','https://huggingface.co/datasets/ibm-research/argument_quality_ranking_30k','CC BY 3.0','예 (출처 표시)','2026-12-31','글쓴이 정보가 없어 모두 미상','댓글처럼 짧은 주장. 찬반은 글쓴이가 고른 값이 아니라 여러 사람이 읽고 매긴 값이라 stance_labels에 넣음.'),11);C={};S=set()
    for f in('train','dev','test'):
        for r in rd(f'/tmp/hf/ibm_{f}.csv').itertuples():
            t=clean(r.argument);k=(r.topic,nk(t))
            if k in S or BAD.search(t):continue
            S.add(k)
            if r.topic not in C:C[r.topic]=d.ctx('motion',r.topic,None,'쟁점')
            i=d.post(context_id=C[r.topic],kind='argument',grp='미상',grp_basis='원자료에 글쓴이 정보가 없음',text=t)
            s={1:'support',-1:'oppose',0:'neutral'}[int(r.stance_WA)]
            d.c.execute('insert into stance_labels values(?,?,?,?,?,?)',(i,r.topic,s,f'사람 여러 명(원자료), 일치도 {r.stance_WA_conf:.2f}',None,None))
    d.close()
def prism():
    d=DB('PRISM대화',('prism','PRISM (여러 나라 사람이 AI와 나눈 가치·쟁점 대화, 2023~2024)','https://huggingface.co/datasets/HannahRoseKirk/prism-alignment','사람이 쓴 글 CC BY 4.0','예 (출처 표시)','2026-12-31','설문의 직업 항목: Student=학생, 일·은퇴·주부 등=비학생, 답하지 않음=미상','AI에게 쓴 말이라 질문이 많음. 자기 의견 표현이 있는 글만 남김. 학생은 거의 만 18세 이상.'),12)
    U={}
    for i,l in enumerate(open('/tmp/chk/prism/survey.jsonl'),1):u=json.loads(l);U[u['user_id']]=(120_000_000+i,u['employment_status'],u['age'])
    OP=re.compile(r"\b(i (?:think|believe|feel|don'?t think|do not think|am against|support|oppose|disagree|agree)|should(?:n'?t)?|in my (?:opinion|view)|must|ought|my (?:opinion|view))\b",re.I);C={}
    for l in open('/tmp/hf/conv.jsonl'):
        c=json.loads(l);ty=c['conversation_type']
        if ty=='unguided':continue
        a,e,ag=U[c['user_id']];g='학생' if e=='Student' else '미상' if e=='Prefer not to say' else '비학생';ct=None
        for h in c['conversation_history']:
            if h['role']!='user':continue
            t=clean(h['content'],True)
            if len(t.split())<8 or not OP.search(t) or BAD.search(t) or (t.endswith('?') and not re.search(r"\bi (think|believe|feel)|my (opinion|view)",t,re.I)):continue
            if ct is None:ct=d.ctx('ai_conversation',cut(clean(c['opening_prompt'],True),200)[0],None,{'values guided':'가치','controversy guided':'논쟁'}[ty],int(c['generated_datetime'][:4]))
            x,tr=cut(t,1500);d.post(context_id=ct,kind='chat_message',grp=g,grp_basis='설문에 직접 답한 직업: '+e,grp_confidence=None if g=='미상' else '높음',who=e+' · '+ag,author_no=a,year=int(c['generated_datetime'][:4]),round=h['turn']+1,text=x,truncated=tr)
    d.close()
def ko():
    d=DB('청와대국민청원',('kr_petitions','청와대 국민청원 (2017~2019, 한국어)','https://github.com/lovit/petitions_archive','저장소에 이용 조건 표시 없음','확인 필요','2026-12-31','글에서 “저는 고등학생입니다”처럼 스스로 밝힌 신분만 사용','한국어. 학생·비학생으로 확인된 글은 모두, 미상은 동의 100명 이상만. 이름은 자동으로 다 지울 수 없어 공개하면 안 됨. own_stance는 청원자가 요구에 찬성한다는 뜻.'),13);an=130_000_000;S=set()
    W=r"(?:저는|전|제가|나는|저희는|안녕하세요[.,! ]*|안녕하십니까[.,! ]*)";B=r"[^.!?\n]{0,28}?"
    END=r"(?:입니다|이에요|예요|에요|이며|이고|인데|이라|으로서|으로써|로서|임다|임니다|이자|재학중|재학 중|에 재학)"
    ST=re.compile(rf"{W}{B}(초등학생|중학생|고등학생|중고등학생|고등학교 ?[1-3]학년(?: ?학생)?|중학교 ?[1-3]학년(?: ?학생)?|고[1-3](?: ?학생)?|중[1-3](?: ?학생)?|수험생|재수생|대학생|대학원생|여고생|남고생|여중생|남중생|학생) ?{END}")
    NS=re.compile(rf"{W}{B}(학부모|엄마|아빠|부모|어머니|아버지|직장인|회사원|교사|선생님|주부|간호사|의사|약사|공무원|자영업자|소상공인|농부|기사|강사|교수|군인|소방관|경찰관|사회복지사|보육교사|가장|취준생|(?:[3-8]0)대(?: ?[가-힣]{{0,6}})?|(?:[3-8]\d)(?:세|살)[^.]{{0,8}}) ?{END}")
    X=re.compile('성관계|강간|성폭행을? ?당|가슴을|자해|자살 ?(?:하고|시도)|죽고 ?싶|강제로 ?추행|음부|성기')
    C=re.compile(r'01[016789][-. ]?\d{3,4}[-. ]?\d{4}')
    for f in sorted(glob.glob('/home/user/lovit/petitions_archive/petitions_20*')):
        for l in open(f):
            r=json.loads(l);t=clean(C.sub('[전화]',r['content']));a=clean(C.sub('[전화]',r['title']))
            if len(t)<40 or X.search(t+a):continue
            k=re.sub(r'\W','',t)[:120]
            if k in S:continue
            h=t[:1500];s=ST.search(h);n=NS.search(h)
            if s and re.search(r'의 (엄마|아빠|부모|학부모)|학생의|선생|둔 |키우|아이',s[0]):s=None
            y=int(r['begin'][:4])
            if s and n:g=('미상','학생이라는 말과 다른 신분이 함께 나옴',None,None)
            elif s:g=('학생','글에서 스스로 밝힘: “'+s[0][-40:]+'”','중간' if s[1]=='학생' else '높음',s[1])
            elif n:g=('비학생','글에서 스스로 밝힘: “'+n[0][-40:]+'”','높음',n[1])
            else:g=('미상','신분을 밝히지 않음',None,None)
            if g[0]=='미상' and r['num_agree']<100:continue
            S.add(k);an+=1;c=d.ctx('petition',a[:300],None,r['category'],y);x,tr=cut(t,2000)
            d.post(context_id=c,kind='petition',lang='ko',grp=g[0],grp_basis=g[1],grp_confidence=g[2],who=g[3],author_no=an,year=y,own_stance='support',own_stance_basis='petition_author',text=x,truncated=tr,signatures=r['num_agree'])
    d.close()
for n in sys.argv[1:]:globals()[n]()
