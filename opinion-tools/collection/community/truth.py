# TruthStance(Zenodo 22664795, CC BY 4.0) 엑셀 → raw/truthsocial.jsonl. 글쓴이 이름은 옮기지 않음
import os,pickle,json,html,re,sys,collections
import issues as I
from multiprocessing import Pool
from python_calamine import CalamineWorkbook
X='new_truths-all-zenodo.xlsx';PK='truth_rows.pkl'  # 엑셀을 읽는 데 1분쯤 걸려 한 번 읽은 것을 남겨 둠
if not os.path.exists(PK):pickle.dump(CalamineWorkbook.from_path(X).get_sheet_by_index(0).to_python(),open(PK,'wb'))
R=pickle.load(open(PK,'rb'));H={k:i for i,k in enumerate(R[0])};R=R[1:]
def seg(m):  # 원자료의 깨진 글자(UTF-8을 맥 글자표로 읽은 것) 되돌리기
    try:return m.group(0).encode('mac_roman').decode('utf-8')
    except Exception:return m.group(0)
def fx(t):
    t=re.sub(r'[^\x00-\x7f]+',seg,html.unescape(str(t or '')))
    t=re.sub(r'<br\s*/?>|</?p>','\n',t);t=re.sub(r'<a [^>]*mention.*?</a>',' @[name] ',t,flags=re.S);t=re.sub(r'<a [^>]*>.*?</a>',' [link] ',t,flags=re.S)
    t=re.sub(r'<emoji:[^>]*>|</?(?:span|div|b|i|em|strong|ul|li|blockquote)[^>]*>','',t)
    return re.sub(r'[üðò]{1,3}\S{0,3}(?=\s|$)','',t).strip()
def f(r):
    g=lambda k:r[H[k]]
    t=fx(g('text'));ro=fx(g('ROOT_content'))
    if not t:return
    if not(I.tag(t) or I.tag(ro)):return
    reply=str(g('is_reply')).lower()=='true';pid=str(g('in_reply_to_id') or '')
    n=lambda x:int(float(x)) if str(x) not in('','None') else None
    pseudo=lambda x:'ts:'+str(x)
    return dict(id=str(g('url')),num=pseudo(g('external_id')),community='Truth Social',kind='댓글' if reply else '새 글',text=t,title=ro[:300],root=pseudo(g('ROOT_ID')),parent=pseudo(pid) if pid else None,ptext=fx(g('in_reply_to_content'))[:500],created=str(g('created_at')),lang='en',likes=n(g('like_count')),replies=n(g('reply_count')),collected='2026-12-31')
if __name__=='__main__':
    c=collections.Counter()
    with Pool() as p,open('raw/truthsocial.jsonl','w') as o:
        for x in p.imap(f,R,2000):
            if x:o.write(json.dumps(x,ensure_ascii=False)+'\n');c[x['created'][:4]]+=1
    print(c)
