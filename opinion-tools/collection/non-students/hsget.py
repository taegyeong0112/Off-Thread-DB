import re,urllib.request,time,os,html,json
def g(u):
    for k in range(3):
        try:return urllib.request.urlopen(u,timeout=60).read().decode('utf8','ignore')
        except Exception as e:err=e;time.sleep(4)
    print('실패',u,err);return ''
B='https://hodspeak.house.virginia.gov';M=[]
for y in range(2020,2027):
    x=g(f'{B}/past_meetings?year={y}');time.sleep(1)
    rows=re.findall(r'(.{0,900}?)href="(/meetings/(\d+)/public_comments)"',x,re.S)
    for a,u,i in rows:
        s=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]*>?',' ',a))).replace('View Comments','').strip();M.append((y,i,s[-140:]))
print(len(M),M[60:64])
json.dump(M,open('/tmp/w/hs/list.json','w'),ensure_ascii=False)
import collections
print(collections.Counter(re.sub(r'\s*\d\d/\d\d/\d{4}.*','',m[2])[-60:] for m in M).most_common(60))
