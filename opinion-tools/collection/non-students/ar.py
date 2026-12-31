import os,sys,re
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from who2 import who2 as who
t=open('/tmp/w/ar/ar.txt').read();t=re.sub(r'\n\d{1,2}\n@@\n','\n',t);t=re.sub(r'\n@@\n','\n',t)
b=re.split(r'Commenter Name:\s*',t)[1:]
d=DB('봉사의무의견_아칸소',('ar_service','아칸소주 봉사활동 75시간 의무화 규정 공개 의견 (2024)','https://arkleg.state.ar.us/Home/FTPDocument?path=/Assembly/Meeting+Attachments/040/26582/D.7.a.PC+DOE+DESE+Rules+Governing+Community+Service+and+Diploma+Requirements+-+PC+Summary.pdf','주 정부 공개 문서. 이용 조건 표시 없음(의견의 저작권은 쓴 사람에게 있을 수 있음)','확인 필요','2026-12-31','문서에 적힌 직함·소속, 없으면 글에서 스스로 밝힌 신분. 둘 다 없으면 미상','이름은 지우고 직함만 남김. 단체 명의 글은 kind=org_comment, 미상. 교육청 직원의 규정 문구 의견이 많아 찬반이 뚜렷하지 않은 글이 섞여 있음. 교육부 답변은 segments에 넣음(made_by=아칸소 교육부).'),44)
cx=d.ctx('regulation','Rules Governing Community Service and Diploma Requirements: 75 hours of community service required to graduate from public high school (Arkansas)','Under the LEARNS Act, public high school students starting with the class of 2027 must complete at least 75 clock hours of documented community service in grades 9-12 to receive a diploma. The state education department asked the public to comment on the rules.','봉사활동 의무',2024,nc=len(b))
nm=set();n=0
for x in b:
    m=re.match(r'(.*?(?:20\d\d))\s*\n?(.*)',x,re.S);h=re.sub(r'\s+',' ',m[1]);body=m[2]
    body=re.sub(r'^\s*Comments?:\s*(?:Submitted electronically\.?)?','',body)
    p=re.split(r'Division Response:',body);txt=p[0];resp=re.sub(r'_{5,}.*','',' '.join(p[1:]),flags=re.S)
    parts=[q.strip() for q in h.split(',')];name=parts[0];role=', '.join(parts[1:-2] if len(parts)>2 else []).strip()
    nm|=set(w for w in name.split() if len(w)>2)
    txt=clean(txt,True)
    for w in filter(None,os.environ.get('EXTRA_NAMES','').split(',')):txt=txt.replace(w,'[name]')  # 본문에 남은 이름은 실행할 때 넣는다
    txt=re.sub(re.escape(name),'[name]',txt)
    for w in name.split()[-1:]:
        if len(w)>3:txt=re.sub(rf'\b{re.escape(w)}\b','[name]',txt)
    org=bool(re.search(r'Association|AAEA|Public School Resource|Advocates',h))
    if org:g=('미상','단체 명의 글: '+(role or name),None,'단체');k='org_comment'
    else:
        k='comment'
        if re.search(r'\bStudent\b',role) and not re.search('Director|Coordinator',role):g=('학생','문서에 적힌 신분: Student','높음','대학(원)생')
        elif role:
            ro=re.search(r"(Interim Superintendent|Asst\. Superintendent|Assistant Superintendent|Superintendent|Executive Director|Director|Principal|Teacher|Educator|Parent|Tax payer|Coordinator|Specialist|Social Worker|LMSW|Emeritus|Former School Board Member|Blogger)",role+' '+h,re.I)
            g=('비학생','문서에 적힌 직함: '+(ro[0] if ro else '학교·교육청 소속'),'높음' ,ro[0].lower() if ro else '학교·교육청 소속')
        else:g=who(txt)
    i=d.post(context_id=cx,kind=k,grp=g[0],grp_basis=g[1],grp_confidence=g[2],who=g[3],author_no=440_000_001+n,year=2024,text=txt,position=len(b)-n);n+=1
    if resp:d.seg(i,1,'agency_response',clean(resp),'아칸소 교육부')
    print(g[0],g[3],'|',role,'|',txt[:150],'...',txt[-60:])
d.close()
