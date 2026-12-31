import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from group import who
import json,glob,collections,random,subprocess,concurrent.futures as F
R='글쓴이가 글에서 스스로 밝힌 신분만 사용. 밝히지 않았으면 미상.'
cut=lambda t,n:(t,0) if len(t)<=n else (t[:n].rsplit(' ',1)[0],1)
key=lambda t:re.sub(r'[^a-z]','',t.lower())[:180]
def regs():
    d=DB('미국정부의견',('us_regs','미국 연방정부 규정 공개 의견 (regulations.gov, 2012~2026)','https://registry.opendata.aws/mirrulations/','공공 기록 (Mirrulations: Public Domain Mark 1.0)','예','2026-12-31',R,'안건마다 최대 4,000건을 무작위로 받음. 같은 양식을 복사해 낸 의견은 하나만 남기고 same_text_count에 횟수를 적음. 공직자·단체 이름 항목은 받지 않음. 첨부파일로만 낸 의견은 빠짐.'),5);an=50_000_000;miss=0
    for f in sorted(glob.glob('/tmp/rg/*.jsonl')):
        L=[json.loads(l) for l in open(f)];h=L[0];B={}
        for r in L[1:]:
            if r['org'] or r.get('govAgencyType'):continue
            t=clean(r['comment'],True)
            if len(t.split())<12 or re.match(r'(please )?(see|find) (the )?attached',t,re.I) or BAD.search(t):continue
            k=key(t);w=who(t)
            if k in B:
                B[k][2]+=1
                if B[k][1][0]=='미상' and w[0]!='미상':B[k][:2]=[t,w]
            else:B[k]=[t,w,1,r]
        if not B:continue
        c=d.ctx('regulation',clean(h['title']),cut(clean(h['abstract'] or ''),1500)[0] or None,h['agency'],int(re.search(r'-(20\d\d)-',h['docket']+'-')[1]) if re.search(r'-(20\d\d)-',h['docket']+'-') else None,nc=h['listed'])
        for t,w,n,r in sorted(B.values(),key=lambda x:(x[3]['postedDate'] or '',x[3]['id'])):
            an+=1;x,tr=cut(t,2500);m=re.match(r'(20\d\d)',r['postedDate'] or r['receiveDate'] or '')
            d.post(context_id=c,kind='public_comment',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],author_no=an,year=int(m[1]) if m else None,text=x,truncated=tr,same_text_count=n)
    d.close()
def uk():
    d=DB('영국의회청원',('uk_petitions','영국 의회 청원 (petition.parliament.uk)','https://petition.parliament.uk/','Open Government Licence v3.0 (영국 정부 공개 자료)','예 (출처 표시)','2026-12-31',R,'청원 하나 = 글 하나. title은 요구 내용이고 own_stance는 청원자가 그 요구에 찬성한다는 뜻. 서명 수는 signatures. 댓글은 없음.'),6);an=60_000_000;S=set()
    for f in('cur','p4','p3','p2','p1'):
        for l in open(f'/tmp/uk/{f}.jsonl'):
            r=json.loads(l);a=clean(r['action'],True);t=clean((r['background'] or '')+' '+(r['additional_details'] or ''),True)
            if r['rej'] in('libellous','offensive','fake-name','honours') or len(t.split())<12 or BAD.search(a+' '+t) or key(t) in S:continue
            S.add(key(t));y=int(r['created_at'][:4]);an+=1;w=who(a+'. '+t)
            c=d.ctx('petition',a,cut(clean(r['gov'] or ''),500)[0] or None,', '.join(r['topics'] or []) if all(isinstance(x,str) for x in r['topics'] or []) else None,y);x,tr=cut(t,2500)
            d.post(context_id=c,kind='petition',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],author_no=an,year=y,own_stance='support',own_stance_basis='petition_author',text=x,truncated=tr,signatures=r['signature_count'])
    d.close()
def pdf(f):return f,subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,timeout=120).stdout.decode('utf8','replace')
def hawaii():
    d=DB('하와이의회의견',('hi_testimony','하와이 주의회 교육위원회 서면 의견 (2023~2026)','https://data.capitol.hawaii.gov/sessions/','공개 기록 (이용 조건 표시 없음)','확인 필요',"2026-12-31",R,'개인 자격으로 낸 의견만. own_stance는 글쓴이가 제출 양식에서 직접 고른 찬성/반대. 이름은 지움.'),7);an=70_000_000;S=set();C={}
    with F.ThreadPoolExecutor(4) as e:
        for f,t in e.map(pdf,sorted(glob.glob('/tmp/hi/pdf/*'))):
            y=int(os.path.basename(f)[:4]);pages=t.split('\f');bill=re.match(r'\d+_([A-Z]+\d+)',os.path.basename(f))[1]
            ti=None
            for pi,p in enumerate(pages):
                H=[m.start() for m in re.finditer(r'Submitted on: ',p)]
                if bill.startswith('GM'):continue  # 인사 임명 동의라 특정인 평가뿐
                for hi,h in enumerate(H):
                    b=p[h:H[hi+1] if hi+1<len(H) else len(p)]
                    m=re.search(r'Testifier Position.*?\n(.*?)\n\s*Comments:\s*\n(.*)',b,re.S)
                    if not m:continue
                    row,body=m[1],m[2]
                    if not re.search(r'Individual',row):continue
                    po=re.search(r'\s(Support|Oppose|Comments)\b',row);nm=re.sub(r'\b(Individual|Support|Oppose|Comments|Written|Testimony|Only|Remotely|In|Person|Via|Zoom)\b',' ',row).split()
                    if hi+1==len(H) and pi+1<len(pages) and 'Submitted on: ' not in pages[pi+1][:400] and body.strip() and body.strip()[-1] not in '.!?”"' and len(body.strip().split('\n')[-1].strip())>60:body+=' '+pages[pi+1][:3000]
                    body=re.sub(r'\n\s*(?:HB|SB|HR|HCR|SR|SCR|GM)-?\d+\S*\s*$','',body)
                    x=clean(body,True)
                    for w in nm:
                        if len(w)>2:x=re.sub(r'\b'+re.escape(w)+r'\b','[name]',x)
                    x=re.sub(r'(\[name\]\W*)+','[name] ',x).strip()
                    if len(x.split())<8 or BAD.search(x):continue
                    k=(bill,y,key(x))
                    if k in S:continue
                    S.add(k);w=who(x);an+=1
                    if (y,bill) not in C:C[y,bill]=d.ctx('bill',(TI.get((y,bill)) or [f'{bill} (하와이 {y})'])[0],(TI.get((y,bill)) or [0,None])[1],'교육',y)
                    z,tr=cut(x,2500);s={'Support':'support','Oppose':'oppose'}.get(po and po[1])
                    d.post(context_id=C[y,bill],kind='testimony',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],author_no=an,year=y,own_stance=s,own_stance_basis='submitted_form' if s else None,own_choice=po and po[1],text=z,truncated=tr)
    d.close()
try:TI={tuple([int(k.split('|')[0]),k.split('|')[1]]):v for k,v in json.load(open('/tmp/hi/titles.json')).items()}
except Exception:TI={}
for n in sys.argv[1:]:globals()[n]()
