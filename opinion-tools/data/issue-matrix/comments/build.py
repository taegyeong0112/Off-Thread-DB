"""안건 행렬을 만들며 이미 읽어 둔 찬반으로, 안건마다 댓글 원문·찬반·추정 찬성률을 묶는다. 새로 채점하지 않는다.
입장만 +1/-1로 넣고 감정 강도, 근거 수준, 공격성은 null로 둔다. 한쪽 의견이 하나도 없는 안건은 비율을 맞출 수 없어 한쪽의견만/에 따로 둔다.
실행: python3 build.py 읽은글폴더 DB폴더 출력폴더        결과에는 댓글 원문이 있으니 레포에 넣지 않는다. 임베딩 모델이 필요하다(embedding-axis/embedder.py)."""
import collections, csv, html, json, os, re, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'scoring'))
import corrected_points as cp, opinion_points as op, prepared_samples as ps

READ = [('읽은글.json', '읽은결과.json'), ('읽은글_2차.json', '읽은결과_2차.json')]
FILE = dict(b='커뮤니티_블루스카이', h='커뮤니티_해커뉴스_사회이슈', n='커뮤니티_노스트르')
REST = [('emotion', '감정 강도', '차분', '격앙'), ('evidence', '근거 수준', '주장만', '근거 제시'), ('aggression', '공격성', '온건', '공격적')]
# 첫 안건 목록에 묶음이 적혀 있지 않고 식도 배우지 않은 안건. 같은 묶음의 여론조사를 배우는 데서 빼려고 적는다
CLUSTER = dict(h1b='immig', student_debt='college', paid_leave='econ', insurer_denial='medical', trans_military='trans', columbus='race', hate_speech='speech', crt_schools='race',
               public_broadcast='media', ukraine_nato='world', snowden='politics', space_mars='spend', lottery='betting', casino='betting', lab_meat='food', vegetarian='food')
table = lambda p: list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
clean = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>|https?://\S+', ' ', t or ''))).strip()


def main(read, db, out):
    says = {r['issue']: r for r in table(os.path.join(HERE, 'statements.tsv'))}; group = {r['key']: r['cluster'] for r in table(os.path.join(HERE, '..', 'wider', 'issues.tsv'))}
    group.update(CLUSTER); group.update({k: t['cluster'] for k, t in cp.model.TRAIN.items()})
    con = {c: sqlite3.connect(os.path.join(db, f + '.db')) for c, f in FILE.items()}; got, seen = collections.defaultdict(list), collections.Counter(); rows = []
    for a, b in READ:
        mark = json.load(open(os.path.join(read, b)))
        for i, x in enumerate(json.load(open(os.path.join(read, a)))):
            seen[x['issue']] += 1
            if str(i) in mark: got[x['issue']].append((x, 1 if mark[str(i)][0] == '+' else -1))
    os.makedirs(os.path.join(out, '한쪽의견만'), exist_ok=True)
    for k in seen:
        s, pts = says[k], []; row = dict(s, read=seen[k], n=0, yes=0, no=0, most=0, cluster=group[k]); rows.append(row)
        for x, sign in got[k]:
            grp, conf, name, url, lic, title, parent = con[x['c']].execute("""select p.grp, p.grp_confidence, s.name, s.url, s.license, (select title from contexts c where c.context_id = p.context_id),
                (select target_excerpt from post_links l where l.post_id = p.id limit 1) from posts p join sources s using(source_id) where p.uid = ?""", (x['uid'],)).fetchone()
            pts.append(dict(id=x['uid'], text=x['text'], text_cut=False, context=clean(parent or (title if x['c'] == 'h' else ''))[:200] or None, kind=x['kind'], genre='커뮤니티', group=grp, group_confidence=conf,
                            year=x['year'], lang='en', source=dict(file=FILE[x['c']], name=name, url=url, license=lic), on=True, scores=dict(stance=sign, **{a[0]: None for a in REST})))
        if not pts: continue
        c = dict(axis='stance')
        if k not in cp.LEARNED: c['same_polls'] = sorted(z for z, t in cp.model.TRAIN.items() if t['cluster'] == group[k])
        spec = dict(version=op.VERSION, issue=k, topic=s['topic'] + ' (미국)', correction=c,
                    axes=[dict(id='stance', name='입장', low='반대 (%s)' % s['low'], high='찬성 (%s)' % s['high'])] + [dict(id=i, name=n, low=l, high=h) for i, n, l, h in REST])
        cells = {z: list(v) for z, v in cp.counts(pts, 'stance').items()}
        r = ps.prepare(dict(scored_by='입장만 Claude가 한 번 읽고 찬성/반대로 표시 (claude-opus-5-6). 나머지 축은 채점 전', points=pts), spec, stats=cells)
        yes = sum(p['scores']['stance'] > 0 for p in pts); no = len(pts) - yes; both = bool(yes and no); r['most'] = ps.room(r) if both else 0
        r['status'] = dict(scored=['stance'], not_scored=[a[0] for a in REST], reviewed=False); op._save(os.path.join(out, '' if both else '한쪽의견만', k + '.json'), r)
        row.update(n=len(pts), yes=yes, no=no, most=r['most'], estimate=r['estimate'])
    both = [r for r in rows if r['yes'] and r['no']]; print('안건 %d개 중 양쪽 의견이 있는 안건 %d개, 댓글 %d개' % (len(rows), len(both), sum(r['n'] for r in both))); return rows


if __name__ == '__main__': main(*sys.argv[1:])
