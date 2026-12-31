# 여론조사가 있는 안건 12개 × 커뮤니티. 글 본문에 안건 단어가 나온 글만 셈(제목만 걸린 댓글은 괄호 열로 따로). 찬반 검색어로 받은 글은 뺌
import sqlite3,glob,csv,os,collections,issues as I
P='tariffs drugs ai_rules healthcare unions nuclear school_choice guns gaza death_penalty ukraine gambling'.split()
C={};T={}
for f in sorted(glob.glob('out/커뮤니티_*.db')):
    c=sqlite3.connect(f)
    for a,i,b,n in c.execute("select m.community,i.issue,i.basis,count(*) from post_issues i join post_meta m using(post_id) where m.stance_query is null group by 1,2,3"):
        if a[:5] in('Lemmy','Stack'):a=a.split('/')[0]
        if os.path.basename(f)=='커뮤니티_레미.db':a='Lemmy'
        (C if b=='글' else T).setdefault(a,collections.Counter())[i]+=n;C.setdefault(a,collections.Counter())
for f in sorted(glob.glob('oldtag/*.csv')):
    k='(기존) '+os.path.basename(f)[:-4];C[k]=collections.Counter()
    for r in csv.reader(open(f)):
        (C[k] if r[3:4] in([],['글']) else T.setdefault(k,collections.Counter()))[r[2]]+=1
w=csv.writer(open('out/안건12개_커뮤니티별_글수.csv','w',encoding='utf-8-sig'));w.writerow(['커뮤니티']+[I.KO[p] for p in P]+['글 20개 이상인 안건 수','글 100개 이상인 안건 수'])
for a in C:
    v=[C[a][p] for p in P];row=[a]+v+[sum(x>=20 for x in v),sum(x>=100 for x in v)];w.writerow(row);print(*row,'| 제목만:',[T.get(a,{}).get(p,0) for p in P])
