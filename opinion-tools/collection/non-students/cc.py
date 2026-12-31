import os,sys,re,collections
os.environ['DB_OUT']='/tmp/out/';sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','shared'))
import pandas as pd
from common import *;from who2 import who2
d=pd.read_pickle('/tmp/w/cc/t.pkl');n=d.article_id.value_counts()
TOP=[k for k in ('온라인 수업','방과후 활동 의무','봉사활동 의무','운전 중 휴대폰','자율주행차','금서','청소년 연애','인터넷 중독','커닝·표절','학교 휴대폰','등교 시간','청소년 아르바이트','인공지능','대중교통·차 없는 도시')]
whole={}
for k in TOP:
    a=d[[k in x for x in d.tp]].article_id.value_counts()
    for i,c in a.items():
        if c>=3 and c/n[i]>=.15:whole.setdefault(i,k)
idx={r.id:i for i,r in enumerate(d.itertuples())}
pick=set(d.index[d.article_id.isin(whole)])
for i,x in enumerate(d.tp):
    if any(k in TOP and k!='대중교통·차 없는 도시' and k!='인공지능' for k in x):
        pick.add(i);p=d.parent_id[i]
        if p==p and int(p) in idx:pick.add(idx[int(p)])
s=d.loc[sorted(pick)].copy();s['created_date']=pd.to_datetime(s.created_date,format='mixed',utc=True)
print(len(whole),len(s))
D=DB('뉴스댓글_civilcomments',('civil_comments','Civil Comments 뉴스 사이트 댓글 (2015~2017)','https://huggingface.co/datasets/google/jigsaw_unintended_bias (받은 사본: huggingface.co/datasets/shuttie/jigsaw-unintended-bias)','CC0 1.0','예','2026-12-31','글에서 스스로 밝힌 신분만 사용, 나머지는 미상. 원자료에 글쓴이 번호가 없어 author_no는 비어 있음','영어권 지역 신문 사이트의 댓글. 기사 제목이 원자료에 없어 title은 비어 있고, 기사 번호는 contexts.body에 있음. category는 단어로 찾은 주제(기계가 붙인 것). 주제 단어가 댓글의 15% 이상인 기사는 댓글 전체, 그 밖에는 주제 단어가 든 댓글과 그 윗댓글만 있음(position은 원래 순서지만 중간이 빠짐). 추천·반대 수는 추가 표 post_votes.'),45)
D.c.execute('create table post_votes(post_id integer references posts,metric text,n integer)')
rank=d[d.article_id.isin(set(s.article_id))].sort_values('id').groupby('article_id').cumcount()+1
mp={};bad=0
for a,g in s.sort_values('id').groupby('article_id'):
    cat=whole.get(a) or collections.Counter(k for x in g.tp for k in x if k in TOP).most_common(1)
    if isinstance(cat,list):cat=cat[0][0] if cat else None
    cx=D.ctx('news_article',None,f'기사 제목 없음. 원자료의 기사 번호 {a}, 매체 번호 {g.publication_id.iloc[0]}. '+('댓글 전체' if a in whole else '주제 단어가 든 댓글과 윗댓글만'),cat,int(g.created_date.dt.year.iloc[0]),nc=int(n[a]))
    for r in g.itertuples():
        t=clean(r.comment_text,True)
        if not t or BAD.search(t):bad+=1;continue
        w=who2(t);i=D.post(context_id=cx,kind='comment',grp=w[0],grp_basis=w[1],grp_confidence=w[2],who=w[3],year=r.created_date.year,text=t,position=int(rank[r.Index]))
        mp[r.id]=i
        for m in('likes','disagree','funny','wow','sad'):
            v=int(getattr(r,m))
            if v:D.c.execute('insert into post_votes values(?,?,?)',(i,m,v))
        if r.parent_id==r.parent_id:D.link(i,'replies_to',mp.get(int(r.parent_id)),None,'원자료의 윗댓글 번호')
print('뺌',bad);D.close()
