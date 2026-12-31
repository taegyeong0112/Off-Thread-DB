import json,sys;sys.argv=['x'];from collect import get,SITES;import datetime as D
o=[];t=D.date.today().isoformat()
for s in SITES:
    u=f'https://api.stackexchange.com/2.3/info?site={s}';d=(get(u).get('items') or [{}])[0]
    for k in('total_users','total_questions','total_answers','questions_per_minute','answers_per_minute'):
        if k in d:o.append(['StackExchange/'+s,k,d[k],t,u,'stackexchange'])
L=set();n=0
for l in open('raw/lemmy.jsonl'):L.add(json.loads(l)['community'])
json.dump(o,open('stats.json','w'));print(len(o),L)
