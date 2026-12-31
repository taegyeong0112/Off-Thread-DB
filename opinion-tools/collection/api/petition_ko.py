# 공공데이터포털 '행정안전부_공개청원 내용 및 처리결과' → 출처별 DB
import os,sys,csv,io,re
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from common import *;from group import who_ko
csv.field_size_limit(10**8)
R=list(csv.DictReader(io.StringIO(open('/tmp/w/dg/15145171.csv','rb').read().decode('cp949','replace'))))
SN='김이박최정강조윤장임한오서신권황안송류유전홍고문양손배백허남심노하곽성차주우구민진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용'
N=[(re.compile(rf'((?:성\s*명|이\s*름|청원인|제안자|작성자|신청인|대표자)\s*[:：]\s*)[{SN}][가-힣○*]{{1,3}}'),r'\1[이름]'),(re.compile(rf'((?:저는|제 이름은|청원인|대표)\s+)[{SN}][가-힣]{{2}}(?=\s*(?:입니다|이라고|라고|올림|드림|\())'),r'\1[이름]'),(re.compile(rf'[{SN}][가-힣]{{2}}(?=\s*(?:올림|드림|배상)\b)'),'[이름]'),(re.compile(r'\b01[016789][-. ]?\d{3,4}[-. ]?\d{4}|\b0\d{1,2}-\d{3,4}-\d{4}'),'[number]'),(re.compile(r'\b\d{6}-[1-4]\d{0,6}'),'[number]')]
def cl(t):
    t=clean(t,False);k=0
    for r,s in N:t,n=r.subn(s,t);k+=n
    return t,k
cut=lambda t,n:(t,0) if len(t)<=n else (t[:n],1)
d=DB('공개청원_청원24',('kr_open_petitions','청원24 공개청원 (2022~2025, 한국어)','https://www.data.go.kr/data/15145171/fileData.do','이용허락범위 제한 없음 (공공데이터포털)','예','2026-12-31','글쓴이가 글에서 스스로 밝힌 신분만 사용. 밝히지 않았으면 미상.',"행정안전부가 공개한 파일(2025-08-01판). 청원 하나 = 글 하나, 댓글은 없음. contexts의 title은 청원 제목, body는 기관의 처리 결과(앞 500자), category는 접수 기관, n_views는 조회수. own_stance는 청원자가 자기 요구에 찬성한다는 뜻. 같은 내용을 되풀이해 낸 청원은 하나만 남기고 same_text_count에 횟수를 적음."),69)
B={};nm=0
for r in sorted(R,key=lambda r:r['청원접수일시']):
    t,k=cl(r['공개용청원내용']);nm+=k;key=re.sub(r'[^가-힣a-z0-9]','',t.lower())[:180]
    if len(t)<25 or BAD.search(t):continue
    if key in B:B[key][1]+=1
    else:B[key]=[t,1,r]
an=690_000_000
for t,n,r in B.values():
    ti,_=cl(r['공개용청원제목']);y=int(r['청원접수일시'][:4]);g=who_ko(ti+'. '+t);an+=1
    v=r['공개청원 조회수'];c=d.ctx('petition',ti,cut(cl(r['처리결과이유'] or '')[0],500)[0] or None,r['접수기관명'],y,None,int(v) if v.isdigit() else None)
    x,tr=cut(t,2500);d.post(context_id=c,kind='petition',grp=g[0],grp_basis=g[1],grp_confidence=g[2],who=g[3],author_no=an,year=y,lang='ko',own_stance='support',own_stance_basis='petition_author',text=x,truncated=tr,same_text_count=n)
print('지운 이름·번호',nm);d.close()
import sqlite3
c=sqlite3.connect('/tmp/out/공개청원_청원24.db')
print(c.execute("select year,count(*) from posts group by 1").fetchall());print(c.execute("select who,count(*) from posts where grp<>'미상' group by 1 order by 2 desc limit 25").fetchall())
for g in('학생','비학생'):
    for r in c.execute("select grp_basis,title from posts_view where grp=? order by random() limit 12",(g,)):print(g,r)
print([(w,c.execute("select count(*) from posts_view where title like ? or text like ?",(f'%{w}%',)*2).fetchone()[0]) for w in('학교','학생','휴대폰','청소년','SNS','틱톡','수능','인공지능','학교폭력','촉법')])
print([r[0][-80:] for r in c.execute("select text from posts where text like '%올림%' or text like '%드림%' order by random() limit 8")])
