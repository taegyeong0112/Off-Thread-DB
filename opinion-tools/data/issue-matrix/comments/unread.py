"""안건마다 검색어가 나온, 아직 읽지 않은 댓글을 100개까지 모은다. 찬반과 점수가 없고 무관한 글도 섞여 있어 나중에 채점할 후보로만 쓴다.
커뮤니티를 돌아가며 뽑아 한 곳으로 쏠리지 않게 하고, 블루스카이와 노스트르가 아니면 글타래 하나에서 4개까지만 쓴다.
실행: python3 unread.py 읽은글폴더 DB폴더 출력폴더        결과에는 댓글 원문이 있으니 레포에 넣지 않는다."""
import collections, csv, html, json, os, random, re, sqlite3, sys
from functools import partial
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.join(HERE, '..'); N, STEP = 100, 15000
DB = ['블루스카이', '해커뉴스_사회이슈', '노스트르', '레미', '레딧', '마지널레볼루션', '마지널레볼루션_2019년까지']       # 트루스소셜은 약관 때문에 뺀다
table = lambda p: list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
clean = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>|https?://\S+', ' ', t or ''))).strip()
PATTERN = {k: v['pattern'] for k, v in json.load(open(os.path.join(UP, 'issues.json'), encoding='utf-8')).items()} | {r['key']: r['pattern'] for r in table(os.path.join(UP, 'wider', 'issues.tsv'))}
SAYS = {r['issue']: r for r in table(os.path.join(HERE, 'statements.tsv'))}; RX = {k: re.compile(PATTERN[k], re.I) for k in SAYS}
path = lambda db, f: os.path.join(db, '커뮤니티_%s.db' % f)


def scan(db, job):
    f, lo, hi = job; c = sqlite3.connect('file:%s?mode=ro&immutable=1' % path(db, f), uri=True); out = []
    made = "and coalesce(m.stance_query, '') = ''" if 'stance_query' in {r[1] for r in c.execute('pragma table_info(post_meta)')} else ''
    for uid, t in c.execute("""select p.uid, p.text from posts p join post_meta m on m.post_id = p.id where p.id >= ? and p.id < ? and p.lang = 'en' and coalesce(m.bot_label, 0) = 0
          and coalesce(m.link_share, 0) = 0 and coalesce(m.repeat_n, 1) < 3 and length(p.text) between 60 and 700 """ + made, (lo, hi)):
        t = clean(t)
        if 60 <= len(t) <= 400: out += [(k, uid, t) for k, r in RX.items() if r.search(t)]
    return f, out


def main(read, db, out):
    used = {(x['issue'], x['uid']) for f in ('읽은글.json', '읽은글_2차.json') for x in json.load(open(os.path.join(read, f)))}; files = [f for f in DB if os.path.exists(path(db, f))]
    con = {f: sqlite3.connect(path(db, f)) for f in files}; jobs, pool = [], collections.defaultdict(lambda: collections.defaultdict(list)); os.makedirs(out, exist_ok=True)
    for f in files:
        ids = [r[0] for r in con[f].execute('select id from posts order by id')] + [2 ** 62]; jobs += [(f, ids[i], ids[min(i + STEP, len(ids) - 1)]) for i in range(0, len(ids) - 1, STEP)]
    with Pool() as p:
        for f, hits in p.imap(partial(scan, db), jobs):
            for k, uid, t in hits:
                if (k, uid) not in used: pool[k][f].append((uid, t))
    for k, s in SAYS.items():
        by, rng, seen, per, got = pool[k], random.Random('x' + k), set(), collections.Counter(), []; matched = sum(map(len, by.values()))
        for f in sorted(by): rng.shuffle(by[f])
        while len(got) < N and any(by.values()):
            for f in sorted(by):
                if not by[f] or len(got) == N: continue
                uid, t = by[f].pop(); key = re.sub(r'\W+', '', t.lower())[:80]
                if key in seen: continue
                thread, year, kind, title, parent = con[f].execute("""select p.context_id, p.year, p.kind, (select title from contexts c where c.context_id = p.context_id),
                    (select target_excerpt from post_links l where l.post_id = p.id limit 1) from posts p where p.uid = ?""", (uid,)).fetchone(); alone = f in ('블루스카이', '노스트르')
                if not alone and per[f, thread] >= 4: continue
                per[f, thread] += 1; seen.add(key); got.append(dict(id=uid, text=t, context=clean(parent or ('' if alone else title))[:200] or None, kind=kind, year=year, source=dict(file='커뮤니티_' + f)))
        with open(os.path.join(out, k + '.json'), 'w', encoding='utf-8') as h:
            json.dump(dict(issue=k, topic=s['topic'] + ' (미국)', matched=matched, note='아직 읽지 않은 댓글. 안건과 무관한 글이 섞여 있고 찬반과 축 점수가 없다. 비율 추정에 쓰지 말 것.', comments=got), h, ensure_ascii=False, indent=1)


if __name__ == '__main__': main(*sys.argv[1:])
