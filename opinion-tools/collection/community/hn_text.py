# 해커뉴스 공개 사본(허깅페이스)에서 한 달 치를 읽어 제목이 이슈인 글타래의 댓글 전체를 저장. python3 hn_old.py 2026-08
import sys,json,re,os,subprocess;import pyarrow.parquet as pq;import issues as I
m=sys.argv[1];f=f'/tmp/c/{m}.pq'
if subprocess.run(['curl','-sfL','-o',f,'--retry','4',f'https://huggingface.co/datasets/open-index/hacker-news/resolve/main/data/{m[:4]}/{m}.parquet']).returncode:sys.exit(m+' 못 받음')
K={};n=s=0;os.makedirs('hntext',exist_ok=True)
# 제목과 상관없이 댓글 본문에 안건 단어가 있는 것만 (찬반 표현이 아니라 안건 이름으로 찾아 비율이 치우치지 않음)
W=['drugs','healthcare','unions','school_choice','guns','death_penalty','ukraine','ai_rules','nuclear','gambling'];PRE=re.compile(r'marijuana|cannabis|weed|drug|medicare|healthcare|health care|payer|obamacare|medicaid|union|right[- ]to[- ]work|voucher|school choice|charter|gun |amendment|assault weap|death penalty|capital punish|ukrain|ai regul|regulat\w+ ai|data cent|nuclear|betting|gambl|prediction market',re.I);T={};U='https://news.ycombinator.com/item?id=%d'
with open(f'hntext/{m}.jsonl','w') as w:
    for b in pq.ParquetFile(f).iter_batches(50000,columns=['id','deleted','type','time','text','dead','parent','title']):
        for r in b.to_pylist():
            if r['deleted'] or r['dead']:continue
            if r['type']==1:T[r['id']]=(r['id'],r['title'] or '')
            elif r['type']==2 and r['parent'] in T:
                z=T[r['id']]=T[r['parent']];x=r['text'] or ''
                if not PRE.search(x) or I.tag(z[1]):continue
                if not any(I.RX[k].search(x) for k in W):continue
                n+=1;w.write(json.dumps({'id':U%r['id'],'community':'HackerNews','kind':'댓글' if r['parent']==z[0] else '답글','text':x,'title':z[1],'root':U%z[0],'parent':None if r['parent']==z[0] else U%r['parent'],'created':str(r['time'])[:19].replace(' ','T')+'Z','lang':'en','likes':None,'replies':None,'bot':False,'q':None,'query':'본문 단어','collected':'2026-12-31T11:05:00Z'},ensure_ascii=False)+'\n')
os.remove(f);print(m,'본문 단어 댓글',n,flush=True)
