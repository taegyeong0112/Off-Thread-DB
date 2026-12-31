# 정리(이름·연락처 지우기), 표 만들기 공통 코드. 쓰는 법은 읽어주세요.md
import sqlite3,re,html,os,hashlib
OUT=os.environ.get('DB_OUT','/tmp/out/')  # 만들 때는 컨테이너 디스크에, 다 되면 공유 폴더로 복사
BAD=re.compile(r"\b(porn\w*|penis|vagina\w*|dick|cock|puss(?:y|ies)|boobs?|tits?|blow ?jobs?|orgasm\w*|masturbat\w*|horny|erection|slut\w*|cunt\w*|nigg\w+|fag\w*|kill(?:ing)? myself|cut(?:ting)? myself|end my life|i want to die|wanna die)\b",re.I)
P=[(re.compile(r'\S+@\S+\.\w+'),'[email]'),(re.compile(r'\S*://\S*|www\.\S+|\b[\w-]+\.(?:com|org|net|edu|gov)/\S+',re.I),'[link]'),(re.compile(r'\+?\d[\d\-. ()]{8,}\d'),'[number]')]
NAME=[(re.compile(r"\b([Mm]y name is|[Mm]y name's|I am|I'm)((?: (?:Dr\.|Mr\.|Mrs\.|Ms\.))?(?: [A-Z][a-z]+(?:-[A-Z][a-z]+)?| [A-Z]\.){2,3})(?=[ ,.;!]|$)"),r'\1 [name]'),(re.compile(r"\b([Mm]y name is|[Mm]y name's) [A-Z][a-z]+"),r'\1 [name]'),(re.compile(r"\b(Sincerely|Respectfully(?: submitted)?|Regards|Best regards|Kind regards|Thank you|Thanks|Yours truly|Signed|Cordially|Warmly|Best|Mahalo|Aloha),?((?: (?:Dr\.|Mr\.|Mrs\.|Ms\.))?(?: [A-Z][\w'’-]+| [A-Z]\.){1,3})(?=\W|$)"),r'\1, [name]')]
def clean(t,names=False):
    t=re.sub(r'<br\s*/?>|</p>',' ',html.unescape(t or ''));t=re.sub(r'</?[a-zA-Z][^>]{0,200}>',' ',t);t=html.unescape(t);t=re.sub(r'[\x00-\x08\x0b-\x1f\x7f]',' ',t)
    for r,s in P:t=r.sub(s,t)
    t=re.sub(r'\s+',' ',t).strip()
    if names:
        for r,s in NAME:t=r.sub(s,t)
    return t
SCHEMA='''
create table sources(source_id text primary key,name text,url text,license text,commercial_ok text,collected_on text,group_rule text,note text);
create table contexts(context_id integer primary key,source_id text references sources,kind text,title text,body text,category text,year integer,n_votes integer,n_views integer,n_comments integer);
create table context_votes(context_id integer references contexts,metric text,side text,n integer);
create table posts(id integer primary key,uid text unique,position integer,source_id text references sources,context_id integer references contexts,kind text,
 grp text check(grp in('학생','비학생','미상')),grp_basis text,grp_confidence text check(grp_confidence in('높음','중간','낮음') or grp_confidence is null),
 author_no integer,age integer,who text,year integer,lang text,round integer,
 own_stance text check(own_stance in('support','oppose','neutral') or own_stance is null),own_stance_basis text,own_choice text,
 text text not null,truncated integer default 0,same_text_count integer default 1,signatures integer);
create table post_links(post_id integer references posts,relation text,target_id integer references posts,target_excerpt text,basis text);
create table post_votes(post_id integer references posts,metric text,n integer);
create table segments(post_id integer references posts,seq integer,kind text,text text,made_by text);
create table author_stances(author_no integer,topic text,stance text,basis text);
-- 아래는 나중에 채우는 빈 표
create table propositions(id integer primary key,post_id integer references posts,text text,made_by text,model text,made_at text);
create table axes(id integer primary key,topic text,name text,low_label text,high_label text,made_by text,made_at text);
create table axis_scores(post_id integer references posts,axis_id integer references axes,score real,made_by text,model text,made_at text);
create table stance_labels(post_id integer references posts,topic text,stance text check(stance in('support','oppose','neutral','unresolved')),made_by text,model text,made_at text);
create view posts_view as select p.*,c.title,c.body as context_body,c.category from posts p left join contexts c using(context_id);
'''
PC='id uid position source_id context_id kind grp grp_basis grp_confidence author_no age who year lang round own_stance own_stance_basis own_choice text truncated same_text_count signatures'.split()
class DB:
    def __init__(s,file,src,no):
        s.path=OUT+file+'.db';s.pos={};s.key={};s.u=set()
        if os.path.exists(s.path):os.remove(s.path)
        s.c=sqlite3.connect(s.path);s.c.executescript(SCHEMA);s.c.execute('insert into sources values(?,?,?,?,?,?,?,?)',src);s.src=src[0];s.base=no*10_000_000;s.n=s.base;s.cn=s.base
    def ctx(s,kind,title,body=None,category=None,year=None,nv=None,nw=None,nc=None):
        s.cn+=1;s.key[s.cn]=(title,year);s.c.execute('insert into contexts values(?,?,?,?,?,?,?,?,?,?)',(s.cn,s.src,kind,title,body,category,year,nv,nw,nc));return s.cn
    def post(s,**k):
        s.n+=1;k['id']=s.n;k['source_id']=s.src;k.setdefault('truncated',0);k.setdefault('same_text_count',1);k.setdefault('lang','en')
        x=k.get('context_id');s.pos[x]=s.pos.get(x,0)+1;k.setdefault('position',s.pos[x])
        h=hashlib.sha1(f"{s.src}|{s.key.get(x)}|{k['position']}|{k['text']}".encode()).hexdigest()[:16];
        while h in s.u:h=hashlib.sha1((h+'+').encode()).hexdigest()[:16]
        s.u.add(h);k['uid']=h
        s.c.execute('insert into posts values('+','.join('?'*len(PC))+')',[k.get(x) for x in PC]);return s.n
    def link(s,*a):s.c.execute('insert into post_links values(?,?,?,?,?)',a)
    def seg(s,*a):s.c.execute('insert into segments values(?,?,?,?,?)',a)
    def close(s):
        for q in('posts(grp)','posts(context_id)','post_links(post_id)','segments(post_id)','author_stances(author_no)'):s.c.execute('create index i_%s on %s'%(re.sub(r'\W','_',q),q))
        s.c.commit();s.c.execute('vacuum')
        print(s.path,round(os.path.getsize(s.path)/1e6,1),'MB',s.c.execute('select kind,grp,count(*),count(distinct author_no),sum(own_stance is not null) from posts group by 1,2').fetchall(),'맥락',s.c.execute('select count(*) from contexts').fetchone()[0],'연결',s.c.execute('select count(*),sum(target_id is not null) from post_links').fetchone(),flush=True);s.c.close()
