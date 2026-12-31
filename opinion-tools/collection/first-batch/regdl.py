# 안건별 의견을 받아 본문과 필요한 항목만 저장 (이름·주소 항목은 저장하지 않음)
import re,sys,json,random,time,html,urllib.parse,http.client,threading,os,ssl,urllib.request,queue
import concurrent.futures as F
B='https://mirrulations.s3.amazonaws.com/';CAP=int(sys.argv[1]);D=sys.argv[2:]
def get(u):
    for a in range(5):
        try:return urllib.request.urlopen(u,timeout=30).read().decode('utf8','replace')
        except Exception:time.sleep(.5+a)
    return ''
def ls(d,cap):
    ag=re.match(r'[A-Z]+',d)[0];p=f'raw-data/{ag}/{d}/text-{d}/comments/';k=[];t=None
    for _ in range(cap):
        q={'list-type':'2','prefix':p,'max-keys':'1000'}
        if t:q['continuation-token']=t
        x=get(B+'?'+urllib.parse.urlencode(q));k+=re.findall(r'<Key>([^<]+\.json)</Key>',x);m=re.search(r'<NextContinuationToken>([^<]+)',x)
        if not m:return k,True
        t=m[1]
    return k,False
KEEP=('comment','title','postedDate','receiveDate','category','commentOnId','docketId','duplicateComments','govAgencyType','organization')
def one(k):
    j=get(B+urllib.parse.quote(k))
    try:d=json.loads(j)['data'];a=d['attributes']
    except Exception:return None
    r={x:a.get(x) for x in KEEP};r['title']=None;r['org']=bool(r.pop('organization'));r['id']=d['id'];return r
t0=time.time()
for d in D:
    f=f'/tmp/rg/{d}.jsonl'
    if os.path.exists(f):continue
    k,full=ls(d,25);random.seed(7);s=k if len(k)<=CAP else random.sample(k,CAP)
    with F.ThreadPoolExecutor(64) as e:R=[r for r in e.map(one,s) if r]
    ag=re.match(r'[A-Z]+',d)[0]
    try:a=json.loads(get(B+f'raw-data/{ag}/{d}/text-{d}/docket/{d}.json'))['data']['attributes']
    except Exception:a={}
    with open(f+'.t','w') as w:
        w.write(json.dumps({'docket':d,'title':a.get('title'),'abstract':a.get('dkAbstract'),'agency':ag,'listed':len(k),'all_listed':full,'got':len(R)})+'\n')
        for r in R:w.write(json.dumps(r)+'\n')
    os.rename(f+'.t',f);print(d,len(k),full,len(R),round(time.time()-t0),flush=True)
