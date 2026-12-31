# 커뮤니티 × 이슈 글 수 표. 0개도 0으로 적는다
import sqlite3,glob,csv,os,collections,issues as I
C=collections.OrderedDict()
for f in sorted(glob.glob('out/커뮤니티_*.db')):
    c=sqlite3.connect(f)
    for a,i,n in c.execute('select m.community,i.issue,count(*) from post_issues i join post_meta m using(post_id) where m.stance_query is null group by 1,2'+' '):
        a=a.split('/')[0] if a[:5] in('Lemmy','Stack') else a;C.setdefault(a,collections.Counter())[i]+=n
C['Bluesky 찬반 검색어로 받은 글(비율 계산 금지)']=collections.Counter(dict(sqlite3.connect('out/커뮤니티_블루스카이.db').execute("select issue,count(*) from post_issues i join post_meta m using(post_id) where m.stance_query is not null group by 1")))
for f in sorted(glob.glob('oldtag/*.csv')):
    k='(기존) '+os.path.basename(f)[:-4];C[k]=collections.Counter()
    for r in csv.reader(open(f)):C[k][r[2]]+=1
with open('out/커뮤니티별_이슈별_글수.csv','w',encoding='utf-8-sig') as w:
    w=csv.writer(w);w.writerow(['이슈','이름']+list(C))
    for k in I.KO:w.writerow([k,I.KO[k]]+[C[a][k] for a in C])
for k in I.KO:print(k,[C[a][k] for a in C])
print(list(C))
