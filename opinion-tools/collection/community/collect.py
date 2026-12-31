# 공식 API에서 사회 이슈 글 모으기. 쓰는 법: python3 collect.py bsky|lemmy|se|hn [--days 3]  (다시 돌리면 새 글만 더해짐)
# 글쓴이 이름과 번호는 저장하지 않는다. 결과는 raw/<커뮤니티>.jsonl, 검색 기록은 raw/<커뮤니티>_searches.jsonl
import sys,os,json,time,re,random,html,threading,urllib.parse,urllib.request,gzip,datetime as D
import concurrent.futures as F
import issues as I
H=os.environ.get('RAW','raw')+'/';os.makedirs(H,exist_ok=True);UA={'User-Agent':'opinion-research/1.0','Accept-Encoding':'gzip'}
now=lambda:D.datetime.now(D.timezone.utc);iso=lambda t:t.strftime('%Y-%m-%dT%H:%M:%SZ')
def get(u,tries=4):
    for a in range(tries):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30);b=r.read()
            return json.loads(gzip.decompress(b) if r.headers.get('Content-Encoding')=='gzip' else b)
        except urllib.error.HTTPError as e:
            if e.code==429:time.sleep(min(120,int(e.headers.get('Retry-After') or 20)));continue
            if e.code in(400,403,404):return {'error':e.code,'body':e.read()[:200].decode('utf8','replace') if e.headers.get('Content-Encoding')!='gzip' else ''}
            time.sleep(2+a*3)
        except Exception:time.sleep(2+a*3)
    return {'error':'fail'}
class Out:
    def __init__(s,n):
        s.p=H+n+'.jsonl';s.q=H+n+'_searches.jsonl';s.seen=set();s.k=threading.Lock()
        if os.path.exists(s.p):s.seen={json.loads(l)['id'] for l in open(s.p)}
        s.f=open(s.p,'a');s.g=open(s.q,'a');s.n=0
    def add(s,r):
        with s.k:
            if r['id'] in s.seen:return False
            s.seen.add(r['id']);r['collected']=iso(now());s.f.write(json.dumps(r,ensure_ascii=False)+'\n');s.n+=1;return True
    def log(s,**k):
        with s.k:k['at']=iso(now());s.g.write(json.dumps(k,ensure_ascii=False)+'\n')
def arg(n,d):return type(d)(sys.argv[sys.argv.index(n)+1]) if n in sys.argv else d
def bsky():
    o=Out('bluesky');days=arg('--days',0);random.seed(11);T=now();W=[]
    if days:W=[(T-D.timedelta(days=i+1),T-D.timedelta(days=i)) for i in range(days)]
    else:
        W=[(T-D.timedelta(days=1),T)]
        for i in range(13):
            e=T-D.timedelta(days=2+i*28+random.randrange(28),hours=random.randrange(24));W.append((e-D.timedelta(days=1),e))
    only=arg('--issue','').split(',') if '--issue' in sys.argv else list(I.QS);ex=arg('--windows',1)
    if ex>1:W=[(T-D.timedelta(days=i*364//(ex*14)+1),T-D.timedelta(days=i*364//(ex*14))) for i in range(ex*14)]
    J=[(k,q,a,b) for k in only for q in I.QS[k] for a,b in W]
    if '--stance' in sys.argv:
        # 1년을 12칸으로 나눠 칸마다 최대 100개
        from stance import SIDE
        W=[(T-D.timedelta(days=(i+1)*30),T-D.timedelta(days=i*30)) for i in range(12)];J=[(k,q,a,b) for q,(k,_) in SIDE.items() for a,b in W];random.shuffle(J)
    def one(j):
        k,q,a,b=j;d=get('https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?'+urllib.parse.urlencode({'q':q,'limit':100,'sort':'latest','lang':'en','since':iso(a),'until':iso(b)}))
        P=d.get('posts');
        if P is None:o.log(issue=k,query=q,since=iso(a),until=iso(b),sort='latest',error=str(d)[:150]);return
        new=0
        for p in P:
            r=p['record'];t=r.get('text') or '';al=p['author'];rp=r.get('reply') or {};em=r.get('embed') or {}
            kind='답글' if rp else '인용' if 'record' in str(em.get('$type')) else '새 글'
            L={x.get('val') for x in (p.get('labels') or [])+(al.get('labels') or [])}
            if L&{'porn','sexual','nudity','graphic-media','!hide','!warn','!no-unauthenticated'}:continue
            lk=(em.get('external') or {}).get('title') if em.get('external') else None
            new+=o.add({'id':p['uri'],'community':'Bluesky','kind':kind,'text':t,'link_title':lk,'parent':(rp.get('parent') or {}).get('uri'),'created':r.get('createdAt'),'lang':(r.get('langs') or [None])[0],'likes':p.get('likeCount'),'replies':p.get('replyCount'),'shares':p.get('repostCount'),'bot':'bot' in L,'q':k,'query':q})
        o.log(issue=k,query=q,since=iso(a),until=iso(b),sort='latest',hits=d.get('hitsTotal'),got=len(P),new=new)
    with F.ThreadPoolExecutor(8) as e:list(e.map(one,J))
    print('bluesky 요청',len(J),'새 글',o.n)
def lemmy():
    # robots.txt의 60초 간격을 지킨다. 게시판마다 글 목록을 받아 제목이 이슈인 글을 고르고, 글마다 댓글을 한 번에 받는다
    o=Out('lemmy');end=time.time()+arg('--minutes',10)*60;so=arg('--sort','TopSixMonths');B='https://lemmy.world/api/v3/';dn=H+'lemmy_done.json';done=json.load(open(dn)) if os.path.exists(dn) else {}
    C=['politics','news','world','technology','fuckcars','fuck_ai','europe@feddit.org','canada@lemmy.ca','unitedkingdom@feddit.uk','progressivepolitics']
    def ask(p,**k):
        t0=time.time();d=get(B+p+'?'+urllib.parse.urlencode(k));o.f.flush();o.g.flush();time.sleep(max(0,60-(time.time()-t0)));return d
    PO={}
    for c in C:
        d=ask('post/list',community_name=c,type_='All',sort=so,limit=50);X=d.get('posts');k=0
        for x in X or []:
            p=x['post'];g=I.tag(p['name'])
            if g and not p.get('nsfw') and x['counts']['comments']>=5 and done.get(str(p['id']),-1)<x['counts']['comments']-10:PO[p['id']]=(g[0],c+' '+x['community']['actor_id'],x);k+=1
        o.log(community='Lemmy/'+c,sort=so,got=len(X or []),issue_posts=k,error=None if X is not None else str(d)[:150])
    # 이슈가 고루 나오게 이슈별로 돌아가며, 댓글 많은 글부터
    G={}
    for i,(g,c,x) in sorted(PO.items(),key=lambda z:-z[1][2]['counts']['comments']):G.setdefault(g,[]).append(i)
    Z=[v[j] for j in range(50) for v in G.values() if j<len(v)];print('이슈 글',len(Z),'이슈',len(G),flush=True)
    for i in Z:
        if time.time()>end:break
        g,c,x=PO[i];p=x['post'];d=ask('comment/list',post_id=i,type_='All',sort='New',max_depth=8,limit=300);X=d.get('comments');new=0
        ho=x['community']['actor_id'].split('/')[2]
        for z in X or []:
            m=z['comment'];pa=m['path'].split('.')
            if m.get('deleted') or m.get('removed'):continue
            new+=o.add({'id':m['ap_id'],'community':'Lemmy/'+x['community']['name']+'@'+ho,'kind':'답글' if len(pa)>2 else '댓글','text':m['content'],'title':p['name'],'root':p['ap_id'],'parent':pa[-2] if len(pa)>2 else None,'num':str(m['id']),'created':m['published'][:19]+'Z','lang':None,'likes':z['counts']['upvotes'],'dislikes':z['counts']['downvotes'],'replies':z['counts']['child_count'],'bot':z['creator']['bot_account'],'q':None,'query':None})
        o.log(community='Lemmy/'+x['community']['name']+'@'+ho,post=p['ap_id'],issue=g,sort='New',hits=x['counts']['comments'],got=len(X or []),new=new)
        if X is not None:done[str(i)]=x['counts']['comments'];json.dump(done,open(dn,'w'))
    print('lemmy 새 글',o.n)
SITES={'politics':'2026-04-01','skeptics':'2026-04-01','law':'2026-04-01','parenting':'2026-04-01','academia':'2026-04-01','economics':'2024-06-01','philosophy':'2025-06-01','christianity':'2025-06-01','sustainability':'2022-01-01'}
def se():
    o=Out('stackexchange');B='https://api.stackexchange.com/2.3/';FI='withbody';days=arg('--days',0)
    for s,since in SITES.items():
        fr=int((now()-D.timedelta(days=days)).timestamp()) if days else int(D.datetime.fromisoformat(since+'T00:00:00+00:00').timestamp());Q={};pg=1;tot=0
        while 1:
            d=get(B+'questions?'+urllib.parse.urlencode({'site':s,'pagesize':100,'page':pg,'order':'desc','sort':'creation','fromdate':fr,'filter':FI}))
            if 'items' not in d:o.log(community=s,error=str(d)[:200]);print(s,d);break
            for q in d['items']:
                tot+=1;t=html.unescape(q['title'])
                if I.tag(t+' . '+' '.join(q['tags']).replace('-',' ')):Q[q['question_id']]=q
            if d.get('backoff'):time.sleep(d['backoff'])
            if not d.get('has_more') or pg>=35 or d.get('quota_remaining',99)<15:break
            pg+=1
        ids=list(Q);new=0
        def rec(x,kind,q):
            return o.add({'id':x['link'] if kind=='질문' else f"https://{s}.stackexchange.com/a/{x['answer_id']}",'community':'StackExchange/'+s,'kind':kind,'text':x.get('body') or '','title':html.unescape(q['title']),'root':q['link'],'parent':None if kind=='질문' else q['link'],'created':iso(D.datetime.fromtimestamp(x['creation_date'],D.timezone.utc)),'lang':'en','likes':x['score'],'replies':q.get('answer_count') if kind=='질문' else None,'bot':False,'license':x.get('content_license'),'q':None,'query':None})
        for q in Q.values():new+=rec(q,'질문',q)
        for i in range(0,len(ids),50):
            p=1
            while 1:
                d=get(B+f"questions/{';'.join(map(str,ids[i:i+50]))}/answers?"+urllib.parse.urlencode({'site':s,'pagesize':100,'page':p,'filter':FI}))
                if 'items' not in d:o.log(community=s,error=str(d)[:200]);break
                for a in d['items']:new+=rec(a,'답변',Q[a['question_id']])
                if d.get('backoff'):time.sleep(d['backoff'])
                if not d.get('has_more'):break
                p+=1
        o.log(community=s,since=iso(D.datetime.fromtimestamp(fr,D.timezone.utc)),sort='creation',questions=tot,issue_questions=len(Q),new=new,quota=d.get('quota_remaining'));print(s,'질문',tot,'이슈 질문',len(Q),'새 글',new,'남은 요청',d.get('quota_remaining'),flush=True)
def hn():
    # 지금 순위에 있는 글(각 최대 500개)에서 이슈 제목만 골라 댓글 전체를 받는다
    o=Out('hackernews');B='https://hacker-news.firebaseio.com/v0/';S=set()
    for l in('topstories','beststories','newstories'):
        x=get(B+l+'.json');S|=set(x if isinstance(x,list) else [])
    g=lambda i:get(B+f'item/{i}.json')
    with F.ThreadPoolExecutor(24) as e:
        A=[x for x in e.map(g,S) if x and x.get('title')];K=[x for x in A if I.tag(x['title']) and x.get('descendants',0)>=3]
        for s in K:
            lv=[(c,None) for c in s.get('kids',[])]
            while lv:
                R=list(e.map(lambda z:(g(z[0]),z[1]),lv));lv=[]
                for c,pa in R:
                    if not c or c.get('deleted') or c.get('dead') or not c.get('text'):continue
                    u=f"https://news.ycombinator.com/item?id={c['id']}"
                    o.add({'id':u,'community':'HackerNews','kind':'답글' if pa else '댓글','text':c['text'],'title':s['title'],'root':f"https://news.ycombinator.com/item?id={s['id']}",'parent':pa,'created':iso(D.datetime.fromtimestamp(c['time'],D.timezone.utc)),'lang':'en','likes':None,'replies':len(c.get('kids',[])),'bot':False,'q':None,'query':None})
                    lv+=[(k,u) for k in c.get('kids',[])]
    o.log(community='HackerNews',sort='top+best+new',stories=len(A),issue_stories=len(K),new=o.n);print('hn 글',len(A),'이슈 글',len(K),'새 댓글',o.n)
if __name__=='__main__':globals()[sys.argv[1]]()
