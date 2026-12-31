# 블루스카이 규칙: 지워진 글은 우리 쪽에서도 지운다. 저장한 글이 아직 있는지 확인해 없으면 raw에서 뺀다. python3 prune.py [확인할 개수]
import json,sys,os,urllib.parse,random,concurrent.futures as F
n=int(sys.argv[1]) if len(sys.argv)>1 else 0;sys.argv=['x'];from collect import get
f='raw/bluesky.jsonl';L=[json.loads(l) for l in open(f)];ids=[r['id'] for r in L]
if n:ids=random.sample(ids,n)
def one(j):
    d=get('https://api.bsky.app/xrpc/app.bsky.feed.getPosts?'+urllib.parse.urlencode([('uris',u) for u in j]))
    return set() if 'posts' not in d else set(j)-{p['uri'] for p in d['posts']}   # 요청이 실패하면 지우지 않는다
G=set()
with F.ThreadPoolExecutor(8) as e:
    for x in e.map(one,[ids[i:i+25] for i in range(0,len(ids),25)]):G|=x
if G:
    with open(f+'.t','w') as w:
        for r in L:
            if r['id'] not in G:w.write(json.dumps(r,ensure_ascii=False)+'\n')
    os.replace(f+'.t',f)
print('확인',len(ids),'지워져서 뺀 글',len(G))
