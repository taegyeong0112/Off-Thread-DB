# 안건 하나의 의견 전체 목록에서 무작위로 받아 대학 이름이 나온 것만 저장. 이름·주소·단체 항목은 저장하지 않음
import sys,re,json,random,time,urllib.parse,urllib.request,os
import concurrent.futures as F
B='https://mirrulations.s3.amazonaws.com/';d=sys.argv[1];CAP=int(sys.argv[2]);END=time.time()+int(sys.argv[3]);ag=d.split('-')[0]
def get(u):
    for a in range(4):
        try:return urllib.request.urlopen(u,timeout=30).read().decode('utf8','replace')
        except Exception:time.sleep(.5+a)
    return ''
kf=f'raw/{d}.keys'
if os.path.exists(kf):k=open(kf).read().split('\n')
else:
    k=[];t=None
    while 1:
        q={'list-type':'2','prefix':f'raw-data/{ag}/{d}/text-{d}/comments/','max-keys':'1000'}
        if t:q['continuation-token']=t
        x=get(B+'?'+urllib.parse.urlencode(q));k+=re.findall(r'<Key>([^<]+\.json)</Key>',x);m=re.search(r'<NextContinuationToken>([^<]+)',x)
        if not m:break
        t=m[1]
    open(kf,'w').write('\n'.join(k))
random.seed(7);s=k if len(k)<=CAP else random.sample(k,CAP)
f=f'raw/{d}.jsonl';df=f'raw/{d}.done';done=set(open(df).read().split()) if os.path.exists(df) else set()
s=[x for x in s if x.rsplit('/',1)[1] not in done]
S=re.compile(r'\b(universit|college|institute|school of|tech\b|UCLA|UC |MIT\b|NYU|USC)',re.I)
def one(x):
    if time.time()>END:return None
    try:j=json.loads(get(B+urllib.parse.quote(x)))['data'];a=j['attributes']
    except Exception:return None
    c=a.get('comment') or ''
    return x.rsplit('/',1)[1],({'id':j['id'],'d':d,'date':a.get('postedDate') or a.get('receiveDate'),'org':bool(a.get('organization') or a.get('govAgencyType')),'comment':c} if S.search(c) else None)
n=m=0
with F.ThreadPoolExecutor(48) as e,open(f,'a') as w,open(df,'a') as g:
    for r in e.map(one,s):
        if not r:continue
        n+=1;g.write(r[0]+'\n')
        if r[1]:m+=1;w.write(json.dumps(r[1])+'\n')
print(d,'목록',len(k),'이번에 받음',n,'대학 단어 있음',m,'전에 받음',len(done),flush=True)
