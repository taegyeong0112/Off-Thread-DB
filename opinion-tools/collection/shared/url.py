import sqlite3,re,glob,sys
r=re.compile(r'\S*://\S*|\b[\w-]+\.(?:com|org|net|edu|gov)/\S+',re.I);tot={}
for f in sys.argv[1:]:
    c=sqlite3.connect(f);n=0
    for t,k,cs in(('posts','id',('text','own_choice')),('contexts','context_id',('title','body')),('post_links','rowid',('target_excerpt',)),('segments','rowid',('text',))):
        for col in cs:
            U=[(r.sub('[link]',x),i) for i,x in c.execute(f"select {k},{col} from {t} where {col} like '%://%' or {col} like '%.com/%' or {col} like '%.org/%'")]
            c.executemany(f'update {t} set {col}=? where {k}=?',U);n+=len(U)
    c.commit();print(f.split('/')[-1],n)
