# 디스코스 게시판(글이 CC BY-NC-SA로 공개된 곳)의 공개 JSON → raw/<이름>.jsonl. 검색(/search)은 robots.txt가 막아 쓰지 않고, 글타래 목록의 제목을 이슈 단어로 고른다.
# python3 discourse.py qt3|cartalk|biologos|peaceful [--pages N] [--minutes M]   한 번에 1초 간격. 글쓴이 이름은 저장하지 않음
import json,sys,time,re,os,urllib.request,argparse,datetime as D
import issues as I
S={'qt3':('forum.quartertothree.com','Quarter to Three',[('everything-else',6)]),
'cartalk':('community.cartalk.com','Car Talk',[('general-discussion',8),('safety',9),('power-fuel',16),('driving-drivers',15),('the-show',7),('buying-selling',13)]),
'biologos':('discourse.biologos.org','BioLogos',[('faith-and-science-conversation',17),('education-forum',15)]),
'peaceful':('discourse.peacefulscience.org','Peaceful Science',[('side',12),('conversation',20),('public',9),('peaceful',8)])}
POL=re.compile(r"\b(politic\w*|trump|biden|harris|obama|congress|senate|republican\w*|democrat\w*|gop|election\w*|supreme court|scotus|legislation|government|legal advice|laws?|bans?|banned|tax\w*|econom\w*|protest\w*|police|electric (?:cars?|vehicles?)|evs?|covid\w*|speed limit\w*|speed cameras?)\b",re.I)
a=argparse.ArgumentParser();a.add_argument('n');a.add_argument('--pages',type=int,default=700);a.add_argument('--minutes',type=float,default=25);a.add_argument('--cap',type=int,default=400);a=a.parse_args()
h,name,cats=S[a.n];end=time.time()+a.minutes*60;last=0
def get(p):
    global last
    for k in range(4):
        time.sleep(max(0,last+1-time.time()));last=time.time()
        try:return json.load(urllib.request.urlopen(urllib.request.Request(f'https://{h}{p}',headers={'User-Agent':'research-collector/1.0','Accept':'application/json'}),timeout=30))
        except urllib.error.HTTPError as e:
            if e.code in(403,404,410):return None
            time.sleep(15*(k+1))
        except Exception:time.sleep(5)
tf=f'raw/{a.n}_topics.json';T=json.load(open(tf)) if os.path.exists(tf) else {}
if not T or a.pages<20:
    for sl,i in cats:
        for p in range(a.pages):
            d=get(f'/c/{sl}/{i}.json?page={p}')
            if not d or not d['topic_list']['topics']:break
            for t in d['topic_list']['topics']:T[str(t['id'])]=dict(title=t['title'],created=t['created_at'],last=t['last_posted_at'],n=t['posts_count'],cat=sl)
            if not d['topic_list'].get('more_topics_url'):break
        print(a.n,sl,p,len(T),flush=True)
    json.dump(T,open(tf,'w'),ensure_ascii=False)
of=f'raw/{a.n}.jsonl';done=set();seen=set()
df=f'raw/{a.n}_done.json'
if os.path.exists(df):done=set(json.load(open(df)))
if os.path.exists(of):seen={json.loads(l)['id'] for l in open(of)}
cand=[(0 if I.tag(t['title']) else 1,k) for k,t in T.items() if (I.tag(t['title']) or POL.search(t['title'])) and (t['last'] or '')>='2018']
cand.sort(key=lambda z:(z[0],-int(T[z[1]]['last'][:4]),-int(z[1])));print(a.n,'글타래 후보',len(cand),'이슈 제목',sum(c[0]==0 for c in cand),flush=True)
o=open(of,'a');sl=open(f'raw/{a.n}_searches.jsonl','a');now=D.date.today().isoformat()
for pr,k in cand:
    if k+T[k]['last'] in done:continue
    if time.time()>end:break
    t=T[k];d=get(f'/t/{k}.json')
    if not d:continue
    P={x['id']:x for x in d['post_stream']['posts']};ids=d['post_stream']['stream'][-a.cap:]
    need=[i for i in ids if i not in P]
    for j in range(0,len(need),50):
        q=get(f'/t/{k}/posts.json?'+'&'.join('post_ids[]=%d'%i for i in need[j:j+50]))
        for x in (q or {}).get('post_stream',{}).get('posts',[]):P[x['id']]=x
    new=0
    for x in P.values():
        u=f'https://{h}/t/{k}/{x["post_number"]}'
        if u in seen or x.get('post_type')!=1 or x.get('hidden'):continue
        c=re.sub(r'<aside class="(?:quote|onebox).*?</aside>',' ',x['cooked'],flags=re.S);c=re.sub(r'<blockquote>.*?</blockquote>',' ',c,flags=re.S);c=re.sub(r'<a class="mention[^>]*>.*?</a>',' @[name] ',c,flags=re.S)
        c=re.sub(r'<img[^>]*>|<div class="(?:lightbox|meta).*?</div>',' ',c,flags=re.S)
        r=x.get('reply_to_post_number');seen.add(u);new+=1
        o.write(json.dumps(dict(id=u,num=f'{k}/{x["post_number"]}',community=name,kind='새 글' if x['post_number']==1 else '댓글',text=c,title=t['title'],root=k,parent=f'{k}/{r}' if r else (None if x['post_number']==1 else f'{k}/1'),created=x['created_at'],lang='en',likes=next((y.get('count',0) for y in x.get('actions_summary',[]) if y['id']==2),0),replies=x.get('reply_count'),collected=now),ensure_ascii=False)+'\n')
    done.add(k+t['last']);sl.write(json.dumps(dict(community=name,issue=(I.tag(t['title']) or [None])[0] if not isinstance(I.tag(t['title']),dict) else next(iter(I.tag(t['title'])),None),query=t['title'],hits=t['n'],got=len(P),new=new,at=now),ensure_ascii=False)+'\n');o.flush();json.dump(sorted(done),open(df,'w'))
print(a.n,'끝',len(done),'/',len(cand),'글',len(seen),flush=True)
