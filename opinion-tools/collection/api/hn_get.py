# Hacker News 월별 보관본에서 주제 글타래(이야기+댓글 전체)와 '나는 학생' 댓글만 골라 저장
import html,re,json,os,subprocess,sys,concurrent.futures as F
import pyarrow.parquet as pq
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'));from group import STU
KID=r"(?:teen\w*|kids?|child(?:ren)?|minors?|under[- ]?1\d|under[- ](?:sixteen|fifteen|thirteen)|students?|young(?:er)? (?:people|adults|users)|youth|adolescen\w+|girls|boys|gen ?z)"
SOC=r"(?:social (?:media|network\w*)|instagram|tik ?tok|facebook|snapchat|youtube|smart ?phones?|cell ?phones?|mobile phones?|phones?|screens?|screen[- ]time|ipads?|internet|roblox|discord|video ?games?|gaming|chatbots?|character\.ai)"
SCH=r"(?:schools?|classrooms?|teachers?|professors?|students?|universit\w+|colleges?|campus\w*|homework|exams?|essays?|education|lectures?|pupils?|k-?12|academi[ac]\w*)"
AI=r"(?:chat ?gpt|gpt-?\d|\bai\b|a\.i\.|artificial intelligence|llms?|generative|claude|gemini|copilot)"
P={
'학교 휴대폰':rf"\b(?:smart|cell|mobile)?[- ]?phones?\b.*\b(?:schools?|classrooms?|students?|pupils)\b|\b(?:schools?|classrooms?|students?|pupils)\b.*\b(?:smart|cell|mobile)?[- ]?phones?\b(?! (?:number|app\b))",
'청소년 SNS·화면':rf"\b{KID}\b.*\b{SOC}\b|\b{SOC}\b.*\b{KID}\b|\bsocial media\b.*\b(?:ban|age|addict\w*|harm\w*|mental|depress\w*)\b|\bage[- ](?:verification|limit|assurance)\b|\b(?:ban\w*|age)\b.*\bsocial media\b",
'틱톡':r"\btik ?tok\b",
'운전 중 휴대폰':r"\btext\w*\b.*\bdriving\b|\bdistracted driv\w+|\bphones?\b.*\b(?:driving|drivers?|behind the wheel)\b|\bdriv(?:ing|ers?)\b.*\b(?:phones?|texting|touchscreens?)\b",
'자율주행차':r"\bself[- ]driving\b|\bdriver-?less\b|\bautonomous (?:car|vehicle|truck|taxi|driving)\w*|\brobo-?taxis?\b|\bwaymo\b|\btesla\b.*\b(?:autopilot|fsd)\b|\b(?:autopilot|fsd)\b.*\btesla\b",
'학교 AI':rf"\b{AI}\b.*\b{SCH}\b|\b{SCH}\b.*\b{AI}\b",
'커닝·표절':r"\bplagiari\w+|\bcheat\w*\b.*\b(?:exams?|students?|schools?|universit\w+|college|class|homework)\b|\b(?:exams?|students?|schools?|universit\w+|college|class|homework)\b.*\bcheat\w*",
'온라인 수업':r"\b(?:online|remote|distance|virtual) (?:school\w*|learning|class\w*|courses?|education|teaching|exams?)\b|\bproctor\w*|\bzoom\b.*\b(?:school|class|students?)\b",
'숙제·시험·등교':r"\bhomework\b|\bstandardi[sz]ed test\w*|\bSATs?\b|\bschool\b.*\b(?:start(?:s|ing)? (?:later|time)|later start)\b|\bstart times?\b.*\bschool|\bgrade inflation\b|\bgifted\b|\bfour[- ]day (?:school )?week\b.*\bschool",
'대학·등록금':r"\bstudent (?:loans?|debt)\b|\btuition\b|\b(?:college|university|degree)\b.*\b(?:worth|cost|need|skip|free|drop\w*|admissions?)\b|\baffirmative action\b|\blegacy admissions?\b",
'학교 생활':r"\b(?:high|middle|public|elementary|primary|secondary|private) schools?\b|\bhomeschool\w*|\bunschool\w*|\bbully\w*|\bcharter schools?\b|\bschool (?:uniforms?|lunch\w*|surveillance|shooting\w*|choice)\b|\bbook ban\w*|\bbann?ed books?\b|\bvoting age\b",
}
P={k:re.compile(v,0 if k=='숙제·시험·등교' and 0 else re.I) for k,v in P.items()}
U='https://huggingface.co/datasets/open-index/hacker-news/resolve/main/data/%s/%s.parquet'
PRE=re.compile(r"\b(?:i am|i['’]m|im|as an?)\b[^.!?]{0,90}?(?:student|year[- ]old|yrs?[- ]old|high ?school|middle ?school|\dth grade|undergrad|freshman|sophomore|\bjunior|\bsenior|\b1[2-8]\b)",re.I)
def dl(m):
    f=f'/tmp/hn/{Y}_{m}.parquet'
    for a in range(4):
        r=subprocess.run(['curl','-sfL','-o',f,'--retry','4',U%(m[:4],m)])
        if r.returncode==0:return f
    return None
M=[f'{y}-{q:02d}' for y in range(2018,2027) for q in range(1,13) if (y,q)<=(2026,8)]
Y=int(sys.argv[1]);W=f'{Y-1}-12' if Y>2018 else None;M=[m for m in M if m[:4]==str(Y) or m==W]
# 앞 해 12월은 해를 넘긴 글타래를 잇는 용도. 겹치는 줄은 합칠 때 id로 하나만 남김
keep={};ns=nc=nu=0;S=open('/tmp/hn/items_%d.jsonl'%Y,'w');SU=open('/tmp/hn/stu_%d.jsonl'%Y,'w')
with F.ThreadPoolExecutor(2) as e:
    fu=[]
    for i,m in enumerate(M):fu.append(None)
    nxt=0
    for i,m in enumerate(M):
        while nxt<len(M) and nxt<i+2:fu[nxt]=e.submit(dl,M[nxt]);nxt+=1
        f=fu[i].result()
        if not f:print('못 받음',m,flush=True);continue
        for b in pq.ParquetFile(f).iter_batches(20000,columns=['id','deleted','type','by','time','text','dead','parent','url','score','title','descendants']):
            for r in b.to_pylist():
                if r['deleted'] or r['dead']:continue
                if r['type']==1:
                    t=r['title'] or '';k=[n for n,p in P.items() if p.search(t)]
                    if k:keep[r['id']]=r['id'];r['k']=k
                    else:continue
                    ns+=1
                elif r['type']==2:
                    x=r['text'] or ''
                    u=html.unescape(x);
                    if PRE.search(u) and STU.search(u):SU.write(json.dumps({'id':r['id'],'by':r['by'],'time':str(r['time']),'text':x})+'\n');nu+=1
                    if r['parent'] not in keep:continue
                    keep[r['id']]=keep[r['parent']];r['root']=keep[r['id']];nc+=1
                else:continue
                r['time']=str(r['time']);S.write(json.dumps(r)+'\n')
        os.remove(f);print(m,ns,nc,nu,flush=True)
S.close();SU.close()
