import sys,os,glob,sqlite3,collections,csv;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
from topics import T
from concurrent.futures import ProcessPoolExecutor
def f(p):
    c=sqlite3.connect(p);R=collections.Counter()
    for i,g,a,t,ti,cat,k in c.execute("select id,grp,author_no,text,coalesce(title,'')||' '||coalesce(substr(body,1,0),''),coalesce(category,''),p.kind from posts p join contexts using(context_id)"):
        for z,r in T.items():
            q=bool(r.search(ti)) or z in cat.split(', ')
            if q:R[z,'맥락',g]+=1
            if r.search(t):R[z,'본문',g]+=1
    return p.split('/')[-1][:-3],R
if __name__=='__main__':
    P=sorted(glob.glob('/tmp/out/*.db'));tot=collections.Counter()
    with ProcessPoolExecutor() as e:
        res=list(e.map(f,P))
    for n,R in res:tot.update(R)
    w=csv.writer(open('/tmp/out/주제별_비학생추가.csv','w',encoding='utf-8-sig'));w.writerow(['주제','출처','맥락기준_비학생','맥락기준_학생','맥락기준_미상','본문기준_비학생','본문기준_학생','본문기준_미상'])
    for z in T:
        for n,R in res+[('합계',tot)]:
            row=[R[z,k,g] for k in('맥락','본문') for g in('비학생','학생','미상')]
            if any(row):w.writerow([z,n]+row)
        print(z,[tot[z,k,g] for k in('맥락','본문') for g in('비학생','학생','미상')],{n:(R[z,'맥락','비학생'],R[z,'본문','비학생']) for n,R in res if R[z,'맥락','비학생']+R[z,'본문','비학생']>15})
