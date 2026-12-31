import sqlite3,glob,re,collections
ids=set();tot=collections.Counter()
for f in sorted(glob.glob('/tmp/out/*.db')):
    c=sqlite3.connect(f);n=f[9:];assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
    R=c.execute('select id,uid,text,grp,year,context_id,who,lang from posts').fetchall()
    assert not ids&{r[1] for r in R} and not ids&{r[0] for r in R};ids|={r[1] for r in R}|{r[0] for r in R}
    bad=c.execute('select count(*) from posts where context_id not in(select context_id from contexts)').fetchone()[0]
    pii=[r[2][max(0,m.start()-25):m.end()+25] for r in R for m in [re.search(r'@\w|\b\d{9,}\b|https?:|(?i:my name is|me llamo|nama saya|meu nome é|mein name|jag heter|adım) \w+',r[2])] if m]
    s=sum(len(r[2]) for r in R);tot.update((r[3],) for r in R)
    print(n,len(R),dict(collections.Counter(r[3] for r in R)),'평균',s//len(R),'연도',dict(collections.Counter(r[4] for r in R)),'고아',bad,'개인정보의심',len(pii),pii[:4])
print(tot)
