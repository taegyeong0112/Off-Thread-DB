import json,os
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as G
H=os.path.dirname(os.path.abspath(__file__))+'/보정표본';S=json.load(open(H+'/summary.json'));wb=Workbook()
def sheet(w,name,head,rows,widths):
    w.title=name;w.append(head)
    for r in rows:w.append(r)
    for c in (c for r in w.iter_rows() for c in r if c.data_type=='f'):c.data_type='s'
    for c in w[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='334155')
    for i,x in enumerate(widths):w.column_dimensions[G(i+1)].width=x
    for r in w.iter_rows():
        for c in r:c.alignment=Alignment(wrap_text=True,vertical='top')
    w.freeze_panes='A2';w.auto_filter.ref=w.dimensions
pct=lambda v:None if v is None else round(v)
sheet(wb.active,'요약',['안건','보정 전 찬성 %','보정 후 찬성 %(목표)','여론조사 찬성 %','선택된 글 수','찬성 글','반대 글','선택 표본 찬성 %','직접 말한 글','비고'],
 [[s['name'],pct(s['before']),pct(s['target']),pct(s['poll']),s['sel'],s['sel_p'],s['sel']-s['sel_p'],pct(s['share']),s['direct'],'반대 글이 없어 뽑을 수 없음' if not s['sel'] else ('10개 미만' if s['sel']<10 else '')] for s in S],[24,13,15,13,12,9,9,13,12,28])
def rows(kind):
    for s in S:
        f=f"{H}/{kind}/points_{s['issue']}.json"
        if os.path.exists(f):
            for p in json.load(open(f))['points']:yield [s['name'],'찬성' if p['scores']['stance']>0 else '반대','직접' if p['direct'] else '짐작',p['text'],p['context'],p['community'],p['year'],p['weight'],p['id']]
h=['안건','입장','입장 근거','글','글이 달린 제목','커뮤니티','연도','가중치','글 번호'];w=[22,8,10,90,40,12,8,9,20]
sheet(wb.create_sheet(),'선택된 표본',h[:7]+h[8:],[r[:7]+r[8:] for r in rows('선택')],w[:7]+w[8:])
sheet(wb.create_sheet(),'전체 글과 가중치',h,rows('가중치'),w)
wb.save(H+'/보정표본.xlsx')
