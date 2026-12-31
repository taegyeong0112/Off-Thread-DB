# regulations.gov 의견(공개 사본 Mirrulations) → 출처별 DB. '운전·자율주행·청소년 온라인 안전·AI' 안건만
import os,sys,json,glob,re
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from who2 import who2;from names1 import scrub
key=lambda t:re.sub(r'[^a-z]','',t.lower())[:180]
cut=lambda t,n:(t,0) if len(t)<=n else (t[:n].rsplit(' ',1)[0],1)
KO={'NHTSA-2013-0137':'운전 중 휴대폰','NHTSA-2010-0053':'운전 중 휴대폰','FMCSA-2010-0096':'운전 중 휴대폰','NTIA-2023-0008':'청소년 온라인 안전','NTIA-2023-0005':'인공지능','NTIA-2023-0001':'개인정보','NTIA-2024-0004':'개인정보·연구 윤리','FMCSA-2018-0346':'청소년 운전 나이','FMCSA-2016-0069':'청소년 운전 나이','FMCSA-2017-0196':'청소년 운전 나이'}
d=DB('미국정부의견_운전·자율주행·온라인안전',('us_regs2','미국 정부 의견: 운전 중 휴대폰, 자율주행차, 청소년 온라인 안전 (2010~2026)','https://www.regulations.gov (받은 사본: https://registry.opendata.aws/mirrulations/)','공공 기록 (Mirrulations: Public Domain Mark 1.0)','예','2026-12-31','글쓴이가 글에서 스스로 밝힌 신분만 사용. 밝히지 않았으면 미상.','번호 5번 미국정부의견.db에 없는 안건만. 단체·공직자 의견과 첨부파일로만 낸 의견은 빠짐. 같은 양식을 복사한 의견은 하나만 남기고 same_text_count에 횟수를 적음. 이 안건들은 거의 성인이 씀.'),60)
an=600_000_000;D=[]
for f in sorted(glob.glob('/tmp/rg/*.jsonl')):
    L=[json.loads(l) for l in open(f)];h=L[0];B={}
    for r in L[1:]:
        if r['org'] or r.get('govAgencyType'):continue
        t=clean(r['comment'],True)
        if len(t.split())<12 or re.match(r'(please )?(see|find) (the )?attached',t,re.I) or BAD.search(t):continue
        k=key(t)
        if k in B:B[k][2]+=1
        else:B[k]=[t,None,1,r]
    D.append((h,sorted(B.values(),key=lambda x:(x[3]['postedDate'] or '',x[3]['id']))))
o,hit=scrub([x[0] for _,b in D for x in b]);it=iter(o);print('지운 이름',sum(hit.values()),hit.most_common(25))
for h,b in D:
    y=int(re.search(r'-(20\d\d)-',h['docket'])[1])
    c=d.ctx('regulation',clean(h['title']),cut(clean(h['abstract'] or ''),1500)[0] or None,h['agency']+', '+KO.get(h['docket'],'자율주행차'),y,nc=h['listed'])
    for x in b:
        t=next(it);w=who2(t);an+=1;z,tr=cut(t,2500);m=re.match(r'(20\d\d)',x[3]['postedDate'] or x[3]['receiveDate'] or '')
        d.post(context_id=c,kind='public_comment',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],author_no=an,year=int(m[1]) if m else None,text=z,truncated=tr,same_text_count=x[2])
d.close()
