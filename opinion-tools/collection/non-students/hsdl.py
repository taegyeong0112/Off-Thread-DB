import json,time,urllib.request,os
M=[m for m in json.load(open('/tmp/w/hs/list.json')) if any(k in m[2] for k in('Education','Transportation','Communications, Tech','logy and Innovation'))]
print(len(M),flush=True)
for y,i,s in M:
    f=f'/tmp/w/hs/{i}.html'
    if os.path.exists(f):continue
    for k in range(3):
        try:open(f,'wb').write(urllib.request.urlopen(f'https://hodspeak.house.virginia.gov/meetings/{i}/public_comments',timeout=60).read());break
        except Exception as e:print(i,e,flush=True);time.sleep(5)
    time.sleep(.7)
print('끝')
