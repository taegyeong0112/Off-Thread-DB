# 해커뉴스 공개 사본(허깅페이스)에서 한 달 치를 읽어 제목이 이슈인 글타래의 댓글 전체를 저장. python3 hn_old.py 2026-08
import sys,json,re,os,subprocess;import pyarrow.parquet as pq;import issues as I
m=sys.argv[1];f=f'/tmp/c/{m}.pq'
if subprocess.run(['curl','-sfL','-o',f,'--retry','4',f'https://huggingface.co/datasets/open-index/hacker-news/resolve/main/data/{m[:4]}/{m}.parquet']).returncode:sys.exit(m+' 못 받음')
K={};n=s=0;os.makedirs('hnold',exist_ok=True);U='https://news.ycombinator.com/item?id=%d'
with open(f'hnold/{m}.jsonl','w') as w:
    for b in pq.ParquetFile(f).iter_batches(50000,columns=['id','deleted','type','time','text','dead','parent','title']):
        for r in b.to_pylist():
            if r['deleted'] or r['dead']:continue
            if r['type']==1:
                if I.tag(r['title'] or ''):K[r['id']]=(r['id'],r['title']);s+=1
            elif r['type']==2 and r['parent'] in K:
                z=K[r['id']]=K[r['parent']]
                if r['text']:
                    n+=1;w.write(json.dumps({'id':U%r['id'],'community':'HackerNews','kind':'댓글' if r['parent']==z[0] else '답글','text':r['text'],'title':z[1],'root':U%z[0],'parent':None if r['parent']==z[0] else U%r['parent'],'created':str(r['time'])[:19].replace(' ','T')+'Z','lang':'en','likes':None,'replies':None,'bot':False,'q':None,'query':None,'collected':'2026-12-31T10:35:00Z'},ensure_ascii=False)+'\n')
os.remove(f);print(m,'이슈 글',s,'댓글',n,flush=True)
