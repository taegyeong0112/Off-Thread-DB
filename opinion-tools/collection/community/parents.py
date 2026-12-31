# 블루스카이 답글·인용의 윗글 본문을 받는다 (답글만 보면 찬반을 알 수 없음). 글쓴이 정보는 저장하지 않음
import json,os,sys,urllib.parse,concurrent.futures as F
sys.argv=['x'];from collect import get
P={json.loads(l)['parent'] for l in open('raw/bluesky.jsonl')}-{None};f='raw/bluesky_parents.jsonl'
if os.path.exists(f):P-={json.loads(l)['id'] for l in open(f)}
P=sorted(P);J=[P[i:i+25] for i in range(0,len(P),25)]
def one(j):
    d=get('https://api.bsky.app/xrpc/app.bsky.feed.getPosts?'+urllib.parse.urlencode([('uris',u) for u in j]));return [(p['uri'],p['record'].get('text') or '') for p in d.get('posts',[]) if not {x.get('val') for x in (p.get('labels') or [])+(p['author'].get('labels') or [])}&{'!no-unauthenticated','porn','sexual','nudity'}]
n=0
with F.ThreadPoolExecutor(8) as e,open(f,'a') as w:
    for R in e.map(one,J):
        for u,t in R:w.write(json.dumps({'id':u,'text':t},ensure_ascii=False)+'\n');n+=1
print('윗글',len(P),'받음',n)
