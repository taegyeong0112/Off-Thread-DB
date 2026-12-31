import json,glob,re,os,urllib.request,concurrent.futures as F,html
K=sorted({(os.path.basename(f)[:4],re.match(r'\d+_([A-Z]+\d+)',os.path.basename(f))[1]) for f in glob.glob('/tmp/hi/pdf/*') if not re.match(r'\d+_GM',os.path.basename(f))})
def g(k):
    for y in(k[0],str(int(k[0])-1)):
        try:t=urllib.request.urlopen(f'https://data.capitol.hawaii.gov/sessions/session{y}/bills/{k[1]}_.HTM',timeout=40).read().decode('cp1252','replace')
        except Exception:continue
        t=re.sub(r'<(style|xml|!--).*?(</\1>|-->)',' ',t,flags=re.S|re.I);t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)))
        r=re.search(r'Report Title: (.*?) Description: (.*?)(?: The summary description|$)',t);
        if r:return k,(r[1].strip()[:200],r[2].strip()[:800])
        m=re.search(r'(?i)(?:relating to|requesting|urging) [^.]{3,160}',t)
        if m:return k,(m[0].strip().capitalize(),None)
    return k,None
with F.ThreadPoolExecutor(3) as e:R=dict(e.map(g,K))
json.dump({'|'.join(k):v for k,v in R.items() if v},open('/tmp/hi/titles.json','w'),ensure_ascii=False);print(len(K),sum(bool(v) for v in R.values()),list(R.items())[:4])
