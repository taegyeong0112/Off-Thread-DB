# 노스트르(공개 프로토콜) 검색 서버에 중립 검색어를 물어 raw/nostr.jsonl. 글쓴이 공개키는 저장하지 않음
import json,sys,os,time,datetime as D,websocket,issues as I
from urllib.parse import urlparse
p=urlparse(os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy'))
def con():return websocket.create_connection('wss://search.nos.today',timeout=25,http_proxy_host=p.hostname,http_proxy_port=p.port,proxy_type='http',http_proxy_auth=(p.username,p.password) if p.username else None,sslopt={'ca_certs':os.path.expanduser('~/.ccr/ca-bundle.crt')})
of='raw/nostr.jsonl';seen={json.loads(l)['id'] for l in open(of)} if os.path.exists(of) else set()
o=open(of,'a');s=open('raw/nostr_searches.jsonl','a');now=D.date.today().isoformat();E=int(time.time());Y=365*86400
W=[(E-(i+1)*Y//4,E-i*Y//4) for i in range(int(sys.argv[1]) if len(sys.argv)>1 else 8)];ws=con();n=0
P12='tariffs drugs ai_rules healthcare unions nuclear school_choice guns gaza death_penalty ukraine gambling'.split()
ALL=P12+[k for k in I.QS if k not in P12]
for k in ALL[int(sys.argv[2])::int(sys.argv[3])] if len(sys.argv)>3 else ALL:
    qs=I.QS[k]
    for q in qs:
        for a,b in W:
            f={'kinds':[1],'search':q.replace('"',''),'since':a,'until':b,'limit':500};g=new=0;err=None
            try:
                ws.send(json.dumps(['REQ','a',f]))
                while 1:
                    m=json.loads(ws.recv())
                    if m[0]=='EVENT':
                        e=m[2];g+=1
                        if e['id'] in seen:continue
                        seen.add(e['id']);new+=1
                        pt=[t for t in e['tags'] if t and t[0]=='e' and len(t)>1]
                        o.write(json.dumps(dict(id='nostr:'+e['id'],num=e['id'],community='Nostr',kind='댓글' if pt else '새 글',text=e['content'][:6000],title='',root=k,parent=pt[-1][1] if pt else None,created=D.datetime.fromtimestamp(e['created_at'],D.timezone.utc).isoformat(),lang='',bot=False,q=k,query=q,collected=now),ensure_ascii=False)+'\n')
                    elif m[0] in('EOSE','CLOSED'):
                        if m[0]=='CLOSED':err=str(m)
                        break
                ws.send(json.dumps(['CLOSE','a']))
            except Exception as x:
                err=repr(x)[:150];time.sleep(3)
                try:ws=con()
                except Exception:pass
            n+=1;s.write(json.dumps(dict(community='Nostr',issue=k,query=q,since=str(a),until=str(b),got=g,new=new,at=now,error=err),ensure_ascii=False)+'\n')
            if n<6 or n%60==0:print(n,k,q,g,new,err,len(seen),flush=True)
            time.sleep(.4)
print('끝',len(seen))
