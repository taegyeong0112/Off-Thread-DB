import sqlite3,random,json
Q="""select i.issue,p.id from posts p join post_issues i on i.post_id=p.id join post_meta m on m.post_id=p.id
where p.lang='en' and coalesce(m.bot_label,0)=0 and coalesce(m.link_share,0)=0 and coalesce(m.repeat_n,1)<=1 and i.basis like ? and length(p.text) between 60 and 450"""
import collections
N={}
for k,f in(('bsky','커뮤니티_블루스카이.db'),('hn','커뮤니티_해커뉴스_사회이슈.db')):
    c=sqlite3.connect(f)
    print(k,c.execute('select basis,count(*) from post_issues group by 1').fetchall(), c.execute('select link_share,count(*) from post_meta group by 1').fetchall(),c.execute('select min(created_utc),max(created_utc) from post_meta').fetchall())
    for i,p in c.execute(Q,('%',)):N.setdefault(i,collections.Counter())[k]+=1
o=sorted(N);random.Random(20261231).shuffle(o)
for i in o:print(i,dict(N[i]))
c=sqlite3.connect('커뮤니티_블루스카이.db');print([r for r in c.execute('select issue,name from issues') if r[0] in('religion',) or 1][-6:])
