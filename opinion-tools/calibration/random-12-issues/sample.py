import sqlite3,random,json,html,re
I=['tariffs','drugs','ai_rules','healthcare','unions','nuclear','school_choice','guns','gaza','death_penalty','ukraine','gambling']
R=random.Random(20261231);out=[]
for k,f in(('b','커뮤니티_블루스카이.db'),('h','커뮤니티_해커뉴스_사회이슈.db')):
    c=sqlite3.connect(f)
    for i in I:
        q="""select p.id,p.text,(select title from contexts x where x.context_id=p.context_id),(select target_excerpt from post_links l where l.post_id=p.id limit 1),i.basis,p.context_id
        from posts p join post_issues i on i.post_id=p.id join post_meta m on m.post_id=p.id where i.issue=? and p.lang='en' and coalesce(m.bot_label,0)=0 and coalesce(m.link_share,0)=0 and coalesce(m.repeat_n,1)<=1 and length(p.text) between 60 and 380"""
        rows=c.execute(q,(i,)).fetchall();g=[r for r in rows if r[4]=='글'];t=[r for r in rows if r[4]!='글'];R.shuffle(g);R.shuffle(t)
        sel=[];per={}
        for r in g+t:
            if k=='h':
                if per.get(r[5],0)>=5:continue
                per[r[5]]=per.get(r[5],0)+1
            sel.append(r)
            if len(sel)==45:break
        print(k,i,'글',len(g),'제목',len(t),'뽑음',len(sel),'글만',sum(r[4]=='글' for r in sel))
        for r in sel:out.append(dict(n=len(out),c=k,i=i,id=r[0],text=re.sub(r'\s+',' ',html.unescape(r[1])),title=r[2] if k=='h' else None,parent=re.sub(r'\s+',' ',r[3] or '')[:110]))
json.dump(out,open('new/s.json','w'),ensure_ascii=False)
print(len(out),sum(len(o['text']) for o in out))
