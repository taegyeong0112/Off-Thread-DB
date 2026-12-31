import sys,json,urllib.request,os,time
rid=sys.argv[1];d='dl/'+rid;os.makedirs(d,exist_ok=True)
for a in range(4):
  try:
    r=json.load(urllib.request.urlopen('https://zenodo.org/api/records/'+rid,timeout=30));break
  except Exception as e: time.sleep(4)
else: print(rid,'fail');sys.exit()
json.dump(r,open(d+'/_meta.json','w'),ensure_ascii=False)
for f in r['files']:
  p=d+'/'+os.path.basename(f['key'])
  if f['size']>12e6 or f['key'].endswith(('.png','.jpg','.R','.py','.sav')) or os.path.exists(p): continue
  for a in range(4):
    try: open(p,'wb').write(urllib.request.urlopen(f['links']['self'],timeout=40).read());break
    except Exception as e: time.sleep(4)
  else: print(rid,'file fail',f['key'])
