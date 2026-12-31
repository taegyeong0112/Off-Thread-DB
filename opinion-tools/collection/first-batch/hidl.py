import re,time,urllib.request,concurrent.futures as F,os
L=[]
for y in(2026,2025,2024,2023):
    h=open(f'/tmp/hi/l{y}.html').read()
    for s,u,n in re.findall(r'(\d+) <A HREF="([^"]+)">([^<]+)',h):
        if re.search(r'_(EDN|EDU|HET|HRE)[_-]',n) and int(s)<20e6 and n.upper().endswith('.PDF'):L.append((y,u,n))
def g(x):
    y,u,n=x;p=f'/tmp/hi/pdf/{y}_{n}'
    if os.path.exists(p):return 1
    for a in range(3):
        try:
            b=urllib.request.urlopen('https://data.capitol.hawaii.gov'+u,timeout=90).read();open(p,'wb').write(b);return 1
        except Exception as e:time.sleep(3*(a+1))
    return 0
os.makedirs('/tmp/hi/pdf',exist_ok=True)
with F.ThreadPoolExecutor(3) as e:print(len(L),sum(e.map(g,L)))
