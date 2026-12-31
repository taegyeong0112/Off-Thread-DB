import os,sys,re,glob,csv,json,collections,docx
import pandas as pd
os.environ['DB_OUT']='/tmp/out/';os.makedirs('/tmp/out',exist_ok=True);sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *; import ods, xml.etree.ElementTree as ET
D='2026-12-31';Z='https://zenodo.org/records/'
W=lambda t:len(re.findall(r'\w+',t))
EMPTY=re.compile(r"^(n/?a|none|no|nothing|nada|ninguno?a?|tidak( ada)?|-+|\.+|ya|yes|sí|si)\W*$",re.I)
only=sys.argv[1:]
def job(f):
    
        if only and f.__name__ not in only: return
        try: f()
        except Exception: import traceback; print('실패',f.__name__); traceback.print_exc(limit=-2)
def dedupe(rows,mn):
    # rows: (글, 나머지). 같은 맥락의 똑같은 글은 하나만 남기고 횟수를 적는다
    c=collections.OrderedDict()
    for t,k in rows:
        t=clean(t,True)
        if W(t)<mn or EMPTY.match(t) or BAD.search(t):continue
        q=t.lower().strip(' .!')
        if q in c:c[q][1]['same_text_count']+=1;c[q][1]['author_no']=c[q][1]['author_no']
        else:c[q]=[t,dict(k,same_text_count=1)]
    return c.values()
U='대학(원)생';H='중·고등학생'
HI=dict(grp='학생',grp_confidence='높음')

@job
def seeflex():
    n=20;B='dl/16788492/seeflex_x/data/'
    d=DB('seeflex_독일고등학생',('seeflex','SEEFLEX 독일 고등학생 영어 시험 글 (2021~2022)',Z+'16788492','CC BY-NC-SA 4.0','아니요',D,'독일 고등학교 10~12학년 영어 시험에서 학생이 직접 쓴 글','의견을 묻는 과제만 넣음. 입장이나 역할을 정해 준 과제는 뺌. 시험지에 손으로 쓴 글을 옮겨 적은 자료라 철자 오류는 원문 그대로임'),n)
    M={r['ID']:r for r in csv.DictReader(open(B+'meta_data_anon.csv',encoding='latin1'))}
    T={r['TASK_ID']:r for r in csv.DictReader(open(B+'tasks_complete.csv',encoding='utf-8-sig')) if r['T.CURR']=='argumentative'}
    for k in('a12gk3_t3a2','b12lk1_t3a2','c12lk1_t3a2'):T.pop(k,None)
    SOC=re.compile(r'worker|pollution|banned|banning|barriers to success|language|Ministry|foster|teenage single|Muslims|Hispanics|Johnson|consumption|COP26|walls|multicultural|student exchanges|Brexit|still be taught|relevan|in school|outdated',re.I)
    au={};cx={};miss=collections.Counter()
    for f in sorted(glob.glob(B+'anon/*/*.xml')):
        r=ET.parse(f).getroot();q='{http://www.tei-c.org/ns/1.0}'
        course=os.path.basename(os.path.dirname(f));task=os.path.basename(f)[:-4].split('_')[-1]
        a=(r.find('.//'+q+'author').text or '');title=r.find('.//'+q+'title').text;key=f'{course}_{title}'
        if key not in T:miss[key in T]+=1;continue
        date=r.find('.//'+q+'date').text or '';y=int(date[:4]) if date[:4].isdigit() else None
        body=r.find('.//'+q+'body')
        for ch in list(body.iter()):  # 교정 표시는 학생이 쓴 원래 표현만 남김
            for e in list(ch):
                if e.tag in(q+'corr',q+'reg',q+'expan'):
                    e.text='';e[:]=[]
        t=' '.join(' '.join(''.join(s.itertext()).split()) for s in body.iter(q+'s')) or ' '.join(''.join(body.itertext()).split())
        if W(t)<30 or BAD.search(t):continue
        P=T[key]
        if P['PROMPT'] not in cx:cx[P['PROMPT']]=d.ctx('question',P['PROMPT'][:160],P['PROMPT']+(f"\n[함께 읽은 글: {P['SOURCE_TEXT_TITLE']}]" if P['SOURCE_TEXT_TITLE'] else ''),'사회·학교' if SOC.search(P['PROMPT']) else '문학',y)
        sid=a.rsplit('_',1)[0];m=M.get(sid,{});ag=m.get('AGE','');au.setdefault(sid,n*10_000_000+len(au)+1)
        d.post(context_id=cx[P['PROMPT']],kind='essay',grp_basis='고등학교 시험에서 쓴 글',who=H,author_no=au[sid],age=int(float(ag)) if re.match(r'\d+(\.0)?$',ag) else None,year=y,text=clean(t,True),**HI)
    d.close()

@job
def cliau():
    n=21;d=DB('cliau_스페인대학생',('cliau_es','스페인어 대학생 포용적 언어(성중립 표현) 설문 (2021~2025)',Z+'19442866','CC BY 4.0','예',D,'대학생만 대상으로 한 설문이고 학년·대학을 적음','스페인어 원문. 한 사람이 여러 질문에 답함. own_choice는 같은 사람이 고른 보기. 세 신문 글의 본문은 원자료에 없어 글쓴이만 적음. 언어 전공 학생이 많음'),n)
    R=list(csv.reader(open(glob.glob('dl/19442866/Resp*')[0],encoding='utf-8-sig',newline=''),delimiter=';'));h=R[0]
    col={6:(9,'언어·성별'),14:(None,'언어·성별'),16:(15,'언어·성별'),18:(17,'언어·성별'),20:(19,'언어·성별'),21:(22,'페미니즘')}
    cx={};nm={6:'포용적 언어란 무엇인가 (정의와 생각)',14:'포용적 언어 교육을 받은 경험',16:'신문 글 1에 얼마나 동의하는가: 이유',18:'신문 글 2에 얼마나 동의하는가: 이유',20:'신문 글 3에 얼마나 동의하는가: 이유',21:'페미니스트가 된다는 것은 무엇인가'}
    for i,(o,c) in col.items():cx[i]=d.ctx('question',h[i].strip(),nm[i]+(f' (고른 보기: {h[o].strip()})' if o else ''),c)
    al={}
    for k,r in enumerate(R[1:]):
        if r[23].strip()!='Sí':continue
        a=n*10_000_000+k+1;y=int(re.search(r'20\d\d',r[0])[0]);ag=int(r[1]) if re.fullmatch(r'\d\d',r[1].strip()) else None
        s={'S':'support','N':'oppose'}
        v=r[9].strip()
        if v in('Sí','No'):d.c.execute('insert into author_stances values(?,?,?,?)',(a,'남성형으로 모두를 가리켜도 된다',s[v[0]],'본인이 고른 답: '+v))
        v=r[7].strip()
        if v in('Creo que es muy importante.','No lo considero nada importante.','Poco importante.'):d.c.execute('insert into author_stances values(?,?,?,?)',(a,'포용적 언어 사용은 중요하다','support' if 'muy' in v else 'oppose','본인이 고른 답: '+v))
        for i,(o,_) in col.items():al.setdefault(i,[]).append((r[i],dict(author_no=a,age=ag,year=y,o=r[o].strip()[:200] if o else None)))
    for i,rows in al.items():
        for t,k in dedupe(rows,4):
            o=k.pop('o');st=None
            if i in(16,18,20) and o:st={'1':'oppose','3':'support','4':'support','5':'support'}.get(o[0])
            d.post(context_id=cx[i],kind='survey_answer',grp_basis='대학생 대상 설문 응답자',who=U,lang='es',text=t,own_choice=o,own_stance=st,own_stance_basis='글에 동의하는 정도를 1~5로 직접 고름 (1=반대, 3~5=동의, 2는 비움)' if st else None,**k,**HI)
    d.close()

@job
def covid_id():
    n=22;d=DB('covid_인도네시아대학생',('id_covid2020','인도네시아 대학생 코로나·원격 수업 설문 (2020년 4월)',Z+'20131298','CC BY 4.0','예',D,'한 대학교 재학생 대상 설문','인도네시아어 원문. 가족 소득, 부모 직업, 전공은 넣지 않음. own_choice는 같은 사람이 고른 답'),n)
    t=pd.read_excel(glob.glob('dl/20131298/Anonymized_Raw*')[0]);C=list(t.columns)
    f=lambda s:next(c for c in C if c.startswith(s))
    eff=f('Apakah PJJ yang dilakukan');bur=f('Apakah PJJ memberatkan')
    Q=[(f('Bagaimana harapan Anda terhadap pemerintah'),'코로나로 피해를 본 사람들을 위해 정부에 바라는 것','코로나'),(f('Bagaimana harapan Anda terhadap pihak kampus'),'코로나로 피해를 본 학생들을 위해 학교에 바라는 것','등록금·학교 지원'),(f('Jika ada kendala'),'원격 수업에서 겪는 어려움','온라인 수업'),(f('Jika Tidak, bagaimana PJJ'),'원격 수업이 효과 없다면 어떤 방식이 좋은가','온라인 수업'),(f('Jika ada pertanyaan, saran'),'그 밖의 질문·제안·불만','온라인 수업')]
    for i,r in t.iterrows():
        for c,topic in((eff,'원격 수업은 효과적이다'),(bur,'원격 수업은 경제적으로 부담된다')):
            if r[c] in('Ya','Tidak'):d.c.execute('insert into author_stances values(?,?,?,?)',(n*10_000_000+i+1,topic,'support' if r[c]=='Ya' else 'oppose','본인이 고른 답: '+r[c]))
    for q,ko,cat in Q:
        x=d.ctx('question',q.strip(),ko,cat,2020)
        rows=[(str(r[q]),dict(author_no=n*10_000_000+i+1,own_choice=f'원격 수업 효과적: {r[eff]} / 경제 부담: {r[bur]}')) for i,r in t.iterrows() if isinstance(r[q],str)]
        for s,k in dedupe(rows,5):d.post(context_id=x,kind='survey_answer',grp_basis='재학생 대상 설문 응답자',who=U,lang='id',year=2020,text=s,**k,**HI)
    d.close()

@job
def liverpool():
    n=23;d=DB('liverpool_생성형AI',('liverpool_genai','영국 리버풀대 생성형 AI 설문의 학생·교직원 자유 답변 (2024, 2026)',Z+'23118843','CC BY 4.0','예',D,'학생용 설문과 교직원용 설문이 따로 있음','답변이 2024년 것인지 2026년 것인지 원자료에 없어 연도를 비움. 같은 사람의 답인지도 알 수 없어 글쓴이 번호를 비움'),n)
    x=pd.read_excel(glob.glob('dl/23118843/Anon*')[0],sheet_name=None);K={r.QuestionCode:r.iloc[2] for r in x['Question key'].itertuples(index=False)} if 0 else {r['QuestionCode']:str(r.iloc[2]).strip() for _,r in x['Question key'].iterrows()}
    for sh,g,w in(('Student text','학생',U),('Staff text','비학생','대학 교직원')):
        t=x[sh]
        for q in sorted(t.QuestionCode.unique()):
            if q in('S1','T1'):continue
            c=d.ctx('question',K[q],None,'인공지능')
            for s,k in dedupe([(str(v),dict(author_no=None)) for v in t[t.QuestionCode==q].Response.dropna()],5):d.post(context_id=c,kind='survey_answer',grp=g,grp_confidence='높음',grp_basis='학생용 설문 응답' if g=='학생' else '교직원용 설문 응답',who=w,text=s,**k)
    d.close()

@job
def aigrade():
    n=24;d=DB('AI채점_오스트리아핀란드',('ai_grading_atfi','AI 에세이 채점을 써 본 오스트리아·핀란드 대학생 소감 (2026년 공개)',Z+'21396767','CC BY 4.0','예',D,'수업에서 AI 채점 도구를 써 본 고등교육 학생','조사 연도가 자료에 없어 비움(공개는 2026년). 질문 원문도 없어 자료 설명으로 대신함'),n)
    t=pd.read_excel(glob.glob('dl/21396767/*.xlsx')[0]);c=d.ctx('question',"Students' experiences with AI-based essay grading",'AI가 에세이를 채점하는 도구를 써 본 소감','인공지능')
    for s,k in dedupe([(str(r['Responses']),dict(author_no=n*10_000_000+i+1)) for i,r in t.iterrows()],4):d.post(context_id=c,kind='survey_answer',grp_basis='고등교육 학생 대상 조사',who=U,text=s,**k,**HI)
    d.close()

@job
def gulf():
    n=25;d=DB('AI채점_걸프대학생',('ai_grading_gulf','걸프 지역 대학생이 본 AI의 글 채점 (2025)',Z+'19634109','CC BY 4.0','예',D,'통번역 수업을 듣는 학부생 대상 설문','영어로 답함. own_choice는 바로 앞 문항에서 고른 답'),n)
    t=pd.read_csv(glob.glob('dl/19634109/survey_resp*.csv')[0]);C=list(t.columns);g=lambda k:next(c for c in C if c.startswith(k) and c not in C[:11])
    for q,o in(('2.','1.'),('8.',None),('9.',None),('11.','10.'),('15.','14.'),('16.',None),('17.',None),('19.','18.'),('21.','20.'),('23.',None)):
        qc=g(q);oc=g(o) if o else None;x=d.ctx('question',qc.strip(),oc.strip() if oc else None,'인공지능',2025)
        rows=[(str(r[qc]),dict(author_no=n*10_000_000+i+1,own_choice=str(r[oc]) if oc and isinstance(r[oc],str) else None)) for i,r in t.iterrows() if isinstance(r[qc],str)]
        for s,k in dedupe(rows,4):d.post(context_id=x,kind='survey_answer',grp_basis='학부생 대상 설문 응답자',who=U,year=2025,text=s,**k,**HI)
    d.close()

@job
def pst():
    n=26;d=DB('AI영상제작_예비교사',('pst_ai_reflection','예비 교사가 AI로 과학 영상을 만들고 쓴 소감문 (2025년 공개)',Z+'15876557','CC BY 4.0','예',D,'교원 양성 과정 재학생(예비 교사)','조사 연도가 없어 비움'),n)
    c=d.ctx('assignment','The Use of AI Tools in Creating Science Communication Content','AI 도구로 과학 영상을 만든 뒤 좋았던 점, 어려웠던 점, AI의 역할을 쓰는 소감문','인공지능');P={};a=None
    for q in docx.Document(glob.glob('dl/15876557/*.docx')[0]).paragraphs:
        m=re.match(r'Participant (\d+)',q.text.strip())
        if m:a=int(m[1])
        elif a and q.text.strip():P.setdefault(a,[]).append(q.text)
    for a,v in P.items():
        s=clean(' '.join(v),True)
        if W(s)>30:d.post(context_id=c,kind='essay',grp_basis='교원 양성 과정 학생',who=U,author_no=n*10_000_000+a,text=s,**HI)
    d.close()

@job
def semaster():
    n=27;d=DB('AI의존_소프트웨어석사생',('se_masters_ai','소프트웨어 전공 석사생의 AI 불안·의존·자신감 인터뷰 발언 (2026)',Z+'23856891','CC BY 4.0','예',D,'석사 과정 학생 23명 인터뷰','인터뷰 전체가 아니라 연구자가 고른 발언'),n)
    KO={'Fear':'AI가 만든 답을 쓸 때 두려운 점','Insecurity':'AI 때문에 불안하거나 자신이 없어진 경험','Dependence':'AI에 얼마나 의존하는가','Confidence':'AI가 자신감에 준 영향','Strategies':'AI를 쓸 때의 대처 방법'}
    for f in sorted(glob.glob('dl/23856891/*coding*.xlsx')):
        k0=os.path.basename(f).split('_')[0];c=d.ctx('interview',f'{k0} associated with AI-generated answers in software engineering',KO[k0],'인공지능',2026)
        t=next(v for s,v in pd.read_excel(f,sheet_name=None).items() if s.startswith('Statements'))
        for s,k in dedupe([(str(r.statement_as_supplied),dict(author_no=n*10_000_000+int(re.search(r'\d+',str(r.participant_id))[0]))) for r in t.itertuples()],5):d.post(context_id=c,kind='interview',grp_basis='석사 과정 학생 인터뷰',who=U,year=2026,text=s,**k,**HI)
    d.close()

@job
def tijuana():
    n=28;d=DB('환경_멕시코청년학생',('tijuana_eco','멕시코 티후아나 학생이 쓴 도시 환경 문제 (2024)',Z+'14975429','CC BY 4.0','예',D,'학생 50명이라고 자료가 밝힘','스페인어 원문을 번역하고 다듬은 글이라 말투 비교에는 쓰지 말 것. 서로 같은 문장이 있거나 AI가 쓴 듯한 짜임의 글은 뺌. 짝이 되는 해결책편(14983037)은 AI가 쓴 듯한 글이 섞여 통째로 뺌'),n)
    X=[]
    for i,g in(('14975429','P'),):
        for f in sorted(glob.glob(f'dl/{i}/*.docx')):
            ps=[q.text.strip() for q in docx.Document(f).paragraphs if q.text.strip()];X.append((g,ps,clean(' '.join(ps),True)))
    G=[{tuple(w[j:j+10]) for j in range(len(w)-9)} for w in (re.findall(r'\w+',x[2].lower()) for x in X)];cn=collections.Counter(y for s in G for y in s);dr=0
    cx={'P':d.ctx('interview',"What are the ecological problems of Tijuana?",'우리 도시의 환경 문제는 무엇인가','환경',2024)};no=0
    for (g,ps,t),s in zip(X,G):
        no+=1
        if any(cn[y]>1 for y in s) or sum(p.endswith(':') and len(p)<60 for p in ps)>=2 or re.search(r'multidimensional|multifaceted|Only through a joint|comprehensive approach|In conclusion, it is essential|crucial to',t):dr+=1;continue
        if W(t)>=30:d.post(context_id=cx[g],kind='essay',grp='학생',grp_confidence='높음' if g=='P' else '중간',grp_basis='자료 설명에 학생이라고 적힘' if g=='P' else '자료 설명: 17~20세, 직장에 다니지 않음',who='학생 (학교급 모름)',author_no=n*10_000_000+no,year=2024,text=t)
    print('티후아나 뺀 글',dr,'/',len(X));d.close()

@job
def fedora():
    n=29;d=DB('미래기술_핀란드고등학생',('fedora_fi','핀란드 고등학생이 상상한 2035~2040년의 기술과 생활',Z+'7752466','CC BY 4.0','예',D,'고등학생(upper-secondary) 에세이 57편에서 뽑은 부분','핀란드어를 영어로 옮긴 글의 발췌. 글쓴이 구분과 쓴 연도가 자료에 없음'),n)
    t=pd.read_excel(glob.glob('dl/7752466/*.xlsx')[0]);c=d.ctx('assignment','Imagine the year 2035 or 2040 and the technological environment in which you would like to live','2035년이나 2040년에 살고 싶은 기술 환경을 상상해 쓰기','미래 기술')
    for s,k in dedupe([(str(v),dict(author_no=None)) for v in t.Quotation.dropna()],8):d.post(context_id=c,kind='essay_excerpt',grp_basis='고등학생 에세이',who=H,text=s,truncated=1,**k,**HI)
    d.close()

@job
def turkey():
    n=30;d=DB('교사말투_튀르키예고등학생',('tr_teacher_cliche','튀르키예 고등학생 토론: 교사의 상처 주는 말버릇 (2026년 공개)',Z+'25428390','CC BY 4.0','예',D,'고등학생 초점 집단 면담. 진행자(Speaker A)는 비학생','튀르키예어 음성을 옮긴 글이라 받아쓰기 오류가 있음. 답글 관계는 바로 앞 발언'),n)
    c=d.ctx('discussion','Öğretmenlerin rahatsız edici klişe sözleri','교사가 학생에게 하는 불쾌한 상투어를 어떻게 보는가','교사·학생 관계');a=None;T=[]
    for q in docx.Document(glob.glob('dl/25428390/*Students*.docx')[0]).paragraphs:
        for l in q.text.split('\n'):
            m=re.match(r'\s*Speaker ([A-H])\s*$',l)
            if m:a=m[1];T.append([a,''])
            elif a:T[-1][1]+=' '+l
    M=[]
    for a,s in T:
        if M and M[-1][0]==a:M[-1][1]+=s
        else:M.append([a,s])
    pv=None
    for a,s in M:
        s=clean(s,True)
        if W(s)<4:continue
        S=a!='A';i=d.post(context_id=c,kind='discussion_turn',grp='학생' if S else '비학생',grp_confidence='높음',grp_basis='고등학생 참가자' if S else '면담 진행자',who=H if S else '연구자·진행자',author_no=n*10_000_000+ord(a)-64,lang='tr',text=s)
        if pv:d.link(i,'replies_to',pv,None,'녹취록에서 바로 앞 발언')
        pv=i
    d.close()

@job
def covid_us():
    n=31;d=DB('온라인수업_미국대학생2020',('us_covid_biology','미국 대학생의 온라인 수업 경험 (2020년 봄)',Z+'6055726','CC0','예',D,'생물학 세미나를 듣는 대학교 1~2학년','연구자가 인용한 짧은 발췌. 파일에는 2019년 봄이라고 적혔지만 자료 설명과 내용은 2020년 봄 코로나 시기임'),n);c=None
    for q in docx.Document('dl/6055726/Student_Responses.docx').paragraphs:
        s=q.text.strip();m=re.match(r'\s*S(\d+):\s*(.+)',s)
        if m and c:
            t=clean(m[2]).strip('“”" ')
            if W(t)>=6:d.post(context_id=c,kind='survey_answer',grp_basis='대학 수업 수강생',who=U,author_no=n*10_000_000+int(m[1]),year=2020,text=t,truncated=1,**HI)
        elif 8<len(s)<110 and not re.match(r'(Student Responses|Spring|COVID|S\d|Common)',s):c=d.ctx('question',s,'코로나로 온라인 수업으로 바뀐 뒤의 경험','온라인 수업',2020)
    d.close()

@job
def entia():
    n=32;d=DB('AI규칙_스페인직업학교',('es_entia_fp','스페인 직업학교 학생·교사가 원하는 AI 교육과 규칙 (2026년 공개)',Z+'22736787','CC BY 4.0','예',D,'학생용 파일과 교사용 파일이 따로 있음','스페인어 원문. own_choice는 같은 사람이 고른 AI 걱정거리. 조사 연도는 자료에 없어 비움'),n)
    for f,g,w,k0 in(('Alumnos','학생','직업학교 학생','formación, recursos'),('Profesorado','비학생','teacher','medidas concretas')):
        t=pd.read_excel(glob.glob(f'dl/22736787/{f}*')[0]);q=next(c for c in t.columns if k0 in c);o=next(c for c in t.columns if 'preocupaciones' in c)
        x=d.ctx('question',q.strip(),None,'인공지능')
        for s,k in dedupe([(str(r[q]),dict(author_no=n*10_000_000+(1000 if g!='학생' else 0)+i+1,own_choice=str(r[o]))) for i,r in t.iterrows() if isinstance(r[q],str)],4):d.post(context_id=x,kind='survey_answer',grp=g,grp_confidence='높음',grp_basis=f'{"학생" if g=="학생" else "교사"}용 설문 응답',who=w,lang='es',text=s,**k)
    d.close()

@job
def dialls():
    n=33;d=DB('교실토론_유럽중학생',('dialls_c','DIALLS 유럽 7개국 14~15세 교실 토론 (2021년 공개)',Z+'4742176','CC BY-NC-SA 4.0','아니요',D,'교실 녹취록에서 S로 표시된 학생. T는 교사','14~15세 반만 넣고 5~9세 반은 뺌. 영어 번역이 있으면 번역문을 넣음. 글이 아니라 말. 그림책·영상을 본 뒤의 토론. 연도 자료 없음'),n)
    import zipfile,io
    z=zipfile.ZipFile(glob.glob('dl/4742176/*.zip')[0]);au={};LG=dict(UK='en',PT='pt',DE='de',LT='lt',ES='ca',CY='el',IL='he')
    for f in sorted(x for x in z.namelist() if re.search(r'_C_.*csv$',x) and 'MACOSX' not in x):
        b=z.read(f)
        for e in('utf-8-sig','cp1252'):
            try:s=b.decode(e);break
            except UnicodeDecodeError:pass
        try:t=pd.read_csv(io.StringIO(s),sep=None,engine='python')
        except Exception as e:print(f,e);continue
        t.columns=[str(c).strip() for c in t.columns];nm=os.path.basename(f)[:-4];co=nm[:2]
        if 'Speech' not in t:print('열 없음',nm,list(t.columns));continue
        c=None;pv=None
        for r in t.to_dict('records'):
            sp=str(r.get('Speaker')).strip();tr=r.get('Translation');en=co=='UK' or nm.endswith('_EN')
            s=tr if isinstance(tr,str) and tr.strip() else r.get('Speech');lg='en' if en or s is tr else LG[co]
            if not isinstance(s,str):continue
            s=clean(re.sub(r'\([^)]*\)|\[…\]','',s),True);S=re.fullmatch(r'S\d+',sp)
            if not(S or sp=='T') or W(s)<12 or BAD.search(s):continue
            if c is None:c=d.ctx('discussion','DIALLS classroom discussion '+re.sub(r'_(?!.*KL).*','',nm),'그림책·영상을 보고 함께 사는 사회, 책임, 소속감을 이야기한 수업 (14~15세 반)','시민·사회')
            k=(nm,sp);au.setdefault(k,n*10_000_000+len(au)+1)
            i=d.post(context_id=c,kind='discussion_turn',grp='학생' if S else '비학생',grp_confidence='높음',grp_basis='녹취록의 학생 표시' if S else '녹취록의 교사 표시',who=H if S else 'teacher',author_no=au[k],lang=lg,text=s)
            if pv:d.link(i,'follows',pv,None,'녹취록에서 앞선 긴 발언(12단어 이상). 직접 답한 것인지는 확인되지 않음')
            pv=i
    d.close()

@job
def essaybr():
    n=34;d=DB('essaybr_브라질고등학생',('essay_br','Essay-BR 브라질 고등학생 논술 (2018년 이후 주제만)','https://github.com/lplnufpi/essay-br','저장소는 MIT라고 표시. 원글은 연구진이 UOL 논술 첨삭 사이트에서 모음','불분명',D,'자료 설명에 고등학생이 쓴 글이라고 적힘. 사람마다 확인한 것은 아님','포르투갈어 원문. 원글의 권리가 불분명하니 공개 레포에는 넣지 말 것. 연도는 주제 설명이나 학생 글 3편 이상에 나온 가장 늦은 연도로, 글을 쓴 해의 추정값. 글쓴이 번호 없음. 일부 글에는 첨삭자의 고친 말이 원래 말 옆에 섞여 있음. 자살·성 관련 주제는 뺌'),n)
    B='git/lplnufpi_essay-br/extended-corpus/';P=pd.read_csv(B+'prompts.csv');E=pd.read_csv(B+'extended_essay-br.csv');sk=0
    import ast
    J=lambda s:'\n'.join(ast.literal_eval(s)) if isinstance(s,str) and s.startswith('[') else str(s)
    for r in P.itertuples():
        b=J(r.description);ys=[int(y) for y in re.findall(r'\b(20[12]\d)\b',b) if int(y)<=2023]
        y=max(ys) if ys else (2020 if re.search('coronav|covid|pandemia',b+r.title,re.I) else None)
        es=E[E.prompt==r.id]
        if not y or y<2018:  # 주제 설명에 없으면 학생 글에 나온 연도로 확인 (서로 다른 글 3편 이상)
            cy=collections.Counter(z for v in es.essay for z in set([int(q) for q in re.findall(r'\b(20(?:1[89]|2[0-3]))\b',v)]+([2020] if re.search('covid|coronav',v,re.I) else [])))
            ok=[z for z,m in cy.items() if m>=3];y=max(ok) if ok else y
        if not y or y<2018 or not(r.id<=22 or 43<=r.id<=97) or re.search('suic|erotiza|estupro',r.title,re.I):sk+=len(es);continue
        c=d.ctx('assignment',r.title.strip(),clean(b)[:3000],r.category if isinstance(r.category,str) else None,y)
        for s,k in dedupe([(J(v),dict(author_no=None)) for v in es.essay],40):d.post(context_id=c,kind='essay',grp='학생',grp_confidence='중간',grp_basis='자료 설명: 고등학생 논술 연습 글',who=H,lang='pt',year=y,text=s,**k)
    print('2018년 이후로 확인되지 않아 뺀 글',sk);d.close()

@job
def stockholm():
    n=35;d=DB('챗GPT표기_스웨덴대학생',('su_chatgpt','스웨덴 대학생: 과제에 챗GPT를 썼다고 밝혀야 하나 (2024년 9월)','https://doi.org/10.17045/sthlmuni.30040633','CC BY 4.0','예',D,'스톡홀름대 학문 윤리 수업 수강생','스웨덴어 원문. 익명 게시판에 쓴 순서대로 넣음. 누가 어느 글에 답했는지는 알 수 없음'),n)
    import pdfplumber
    with pdfplumber.open('dl/fig/30040633_originaltextcommentsinSwedish.pdf') as p:t='\n'.join(q.extract_text() or '' for q in p.pages)
    c=d.ctx('question','Bör jag nämna att jag har använt ChatGPT för att lösa en akademisk uppgift?','학술 과제를 할 때 챗GPT를 썼다고 밝혀야 하는가','인공지능',2024)
    for s in re.split(r'ANONYM\w*\s+\d+/\d+/\d+\s+[\d :]+[AP]M',t)[1:]:
        s=clean(re.sub(r'\n\d\d/\d\d/\d{4}\b','',s),True)
        if W(s)>=3:d.post(context_id=c,kind='comment',grp_basis='대학 수업 수강생',who=U,lang='sv',year=2024,text=s,**HI)
    d.close()

@job
def tuwe():
    n=36;d=DB('tuwe_튀르키예대학생',('tuwe','튀르키예 대학생 영어 논술 TUWE (2019년 9월 이전)','https://data.mendeley.com/datasets/jhv9tgx2jy/1','CC BY 4.0','예',D,'대학 영어교육과 1~2학년','쓴 해가 자료에 없음(2019년 9월에 묶은 파일). 2018년 이후에 썼는지 확인되지 않음. 맥락의 주제는 글에 많이 나온 낱말로 묶은 것이고 실제 과제 문구가 아님. 참고문헌은 뺌'),n)
    t=open('dl/men/jhv9tgx2jy_TUWE_all_texts_15.09.2019.txt',encoding='utf-8-sig').read()
    K={'이민':r'\b(im|e)?migra\w+','육아 방식':r'\bparent\w*','직업 고르기':r'\b(job|career|occupation|profession)s?\b','인구 증가':r'\bpopulation\b','청소년 폭력':r'\bviolen\w+'};E={'이민':'Migration','육아 방식':'Parenting','직업 고르기':'Job selection','인구 증가':'Population explosion','청소년 폭력':'Violence among youngsters','그 밖의 주제':'Other topics'};cx={};seen=set()
    for m in re.finditer(r'TUWE \((\d+)\)\. ?txt\s*(.*?)(?=TUWE \(\d+\)\. ?txt|\Z)',t,re.S):
        b=re.sub(r'\*{5,}','',m[2]);b=re.split(r'\n\s*(?:REFERENCES?|References?|WORKS? CITED|Works? Cited|BIBLIOGRAPHY|Bibliography)\b',b)[0];b=re.sub(r'\[[ivx\d]+\]','',b)
        s=clean(b,True)
        if W(s)<80 or BAD.search(s) or s[:200] in seen:continue
        seen.add(s[:200]);cn={k:len(re.findall(v,s,re.I)) for k,v in K.items()};k=max(cn,key=cn.get)
        if cn[k]<6:k='그 밖의 주제'
        if k not in cx:cx[k]=d.ctx('assignment',E[k],k,k)
        d.post(context_id=cx[k],kind='essay',grp_basis='영어교육과 학부생',who=U,author_no=None,text=s,**HI)
    d.close()
