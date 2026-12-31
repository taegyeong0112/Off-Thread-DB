-- 출처마다 이 구조의 SQLite 파일을 하나씩 만든다. 글(posts)과 맥락(contexts)이 중심이고, 나머지는 원자료에 있을 때만 채운다.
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
