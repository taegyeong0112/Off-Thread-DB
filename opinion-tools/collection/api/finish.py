# "as a student, I would have…"처럼 지난 일일 수 있는 말만 근거인 글은 학생에서 미상으로 돌리고, 전체 점검
import sqlite3,glob,re,os
for f in sorted(glob.glob('/tmp/out/*.db')):
    c=sqlite3.connect(f);R=[]
    for i,b in c.execute("select id,grp_basis from posts where grp='학생'"):
        q=b.split('“')[-1]
        if re.match(r'as an? ',q,re.I) and not re.search(r'current',q,re.I):R.append((i,))
    c.executemany("update posts set grp='미상',grp_basis='\"as a student\"라고만 해서 지금 학생인지 알 수 없음',grp_confidence=null,who=null where id=?",R);c.commit()
    o=c.execute
    print(os.path.basename(f),round(os.path.getsize(f)/1e6,1),'되돌림',len(R),dict(o("select grp,count(*) from posts group by 1").fetchall()),'글쓴이',dict(o("select grp,count(distinct author_no) from posts group by 1").fetchall()),o("select min(year),max(year) from posts").fetchone(),'답글',o("select count(target_id) from post_links").fetchone()[0],
     '점검',o("pragma integrity_check").fetchone()[0],[o("select count(*) from posts where text like ?",(p,)).fetchone()[0] for p in('%http://%','%https://%','%&#x%','%@gmail%')],o("select count(*),count(distinct uid),min(id),max(id) from posts").fetchone(),'중고생',o("select count(*),count(distinct author_no) from posts where who='중·고등학생'").fetchone())
    c.close()
