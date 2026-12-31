# 이미 있던 DB에 같은 이슈 기준을 적용해 (파일, 글 번호, 이슈) 표를 만든다. python3 tagold.py 파일이름 제목|글
import sys,sqlite3,csv,collections,issues as I
f,mode=sys.argv[1:3];c=sqlite3.connect(f'file:/tmp/c/old/{f}.db?mode=ro',uri=True);T={i:I.tag(t or '') for i,t in c.execute('select context_id,title from contexts')};n=0
w=csv.writer(open(f'oldtag/{f}.csv','w'))
for i,k,t,g,y in c.execute('select id,context_id,substr(text,1,1500),grp,year from posts'):
    S={x:'제목' for x in T.get(k,[])}
    if mode=='글':
        for x in I.tag(t):S.setdefault(x,'글')
    for x,b in S.items():w.writerow([f,i,x,b,g,y or '']);n+=1
print(f,n,flush=True)
