import json,re,time,urllib.request,concurrent.futures as F,os,sys
def get(u):
    for a in range(5):
        try:return json.load(urllib.request.urlopen(u,timeout=40))
        except Exception as e:time.sleep(2*(a+1))
    return None
K=('action','background','additional_details','state','signature_count','created_at','rejected_at','topics')
for name,base in [('cur','https://petition.parliament.uk/petitions.json?state=all')]+[(f'p{i}',f'https://petition.parliament.uk/archived/petitions.json?parliament={i}&state=all') for i in(4,3,2,1)]:
    d=get(base);n=int((re.search(r'page=(\d+)',d['links']['last'] or 'page=1') or [0,1])[1]);print(name,n,flush=True)
    miss=0
    with open(f'/tmp/uk/{name}.jsonl','w') as w,F.ThreadPoolExecutor(5) as e:
        for r in e.map(lambda p:get(base+f'&page={p}'),range(1,n+1)):
            if not r:miss+=1;continue
            for x in r['data']:
                a=x['attributes'];o={k:a.get(k) for k in K};o['id']=x['id'];o['rej']=(a.get('rejection')or{}).get('code');o['gov']=((a.get('government_response')or{}).get('summary'));w.write(json.dumps(o)+'\n')
    print(name,'done miss',miss,flush=True)
