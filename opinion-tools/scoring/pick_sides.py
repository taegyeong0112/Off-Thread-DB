"""안건마다 찬성 글과 반대 글을 원문 DB에서 100개씩 뽑는다. AI를 부르지 않고, 네 축 점수도 매기지 않는다.
먼저 커뮤니티 글에서 단어 규칙에 걸린 글을 쓰고, 모자라면 토론 사이트에서 글쓴이가 직접 찬성이나 반대를 고르고 쓴 글로 채운다.

  python3 pick_sides.py pick  DB_폴더 결과_폴더 --issues drugs,guns,religion [--per-side 100]     뽑기 → 결과_폴더/안건.json
  python3 pick_sides.py sheet 결과_폴더 drugs 시험지.txt [--n 30]                                    찬성과 반대를 섞고 어느 쪽인지 가린 시험지
  python3 pick_sides.py check 결과_폴더 drugs 답.txt                                                 읽고 적은 답으로 맞는 비율을 잰다

결과에는 원문이 들어 있으므로 공개 레포에 올리지 않는다. 형식과 한계는 COLLECT.md 참고.
"""
import argparse, collections, hashlib, html, json, multiprocessing, os, random, re, sqlite3
import stance_rules as sr
from point_stats import wilson

DB = ['블루스카이', '해커뉴스_사회이슈', '노스트르', '레딧', '레미', '마지널레볼루션', '마지널레볼루션_2019년까지', '바이오로고스', '카토크', '쿼터투스리', '피스풀사이언스', '스택익스체인지_최근']     # 트루스소셜은 약관 때문에 뺀다
SIDED = ['토론글', '설문투표', '의견글']     # debate.org(2007~2018). 글쓴이가 고른 편이 적혀 있고, 의견글은 첫 단어가 Yes나 No인 것만 쓴다. 비상업 이용 조건
PER_SIDE, LENGTH, PASS = 100, (30, 600), .5
HARM = re.compile(r"\b(kill (your|him|her|them)sel(f|ves)|kys|(should|must|deserve to) (all )?(die|be (shot|killed|hanged|exterminated))|n[i1]gg\w*|fagg?ots?|kikes?|tranny|trannies|retards?|subhumans?|vermin)\b|\b\d{3}[-. ]\d{3}[-. ]\d{4}\b|\S+@\S+\.\w{2,}", re.I)      # 눈에 띄는 것만 거른다
TALK = re.compile(r"\b(opponents?|forfeit\w*|(this|my|the|a|another) debate|debat(e|ing) (this|you|me)|i accept|acceptance|(first|next|last|final|this|second) round|rd\.? ?\d|round \d|rebut\w*|refut\w*|contentions?|burden of proof|bop|devil'?s advocate|resolution|vote (for )?(pro|con)|pro|con|good luck|voters)\b|\[user\]", re.I)      # 토론 진행에 대한 말. 댓글로 보여 주기에 알맞지 않다
clean = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>|https?://\S+', ' ', t or ''))).strip()


def own(t):
    """남의 말을 옮긴 줄('>'로 시작)을 뺀 글. 규칙은 본인이 쓴 말에만 댄다"""
    return clean(re.sub(r'(?m)^[ \t]*>.*$', '', html.unescape(re.sub(r'<p>|<br ?/?>', '\n', t or ''))))


def posts(path, community, want=lambda t: True, span=(0, 1 << 62)):
    """봇, 링크 공유, 세 번 이상 되풀이된 글을 뺀 영어 글. want는 소문자로 바꾼 글을 먼저 걸러 내는 함수"""
    c = sqlite3.connect('file:%s?mode=ro' % path, uri=True); c.row_factory = sqlite3.Row
    for r in c.execute("""select p.uid, p.author_no, p.year, p.text, p.context_id, x.title, s.name, s.url, s.license from posts p join post_meta m on m.post_id = p.id left join contexts x on x.context_id = p.context_id left join sources s on s.source_id = p.source_id
          where p.lang = 'en' and coalesce(m.bot_label, 0) = 0 and coalesce(m.link_share, 0) = 0 and coalesce(m.repeat_n, 1) < 3 and length(p.text) between ? and ? and p.id >= ? and p.id < ?""", (LENGTH[0], LENGTH[1] * 3, *span)):
        if not want(r['text'].lower().replace('’', "'").replace('&#x27;', "'")): continue
        t = clean(r['text'])
        if LENGTH[0] <= len(t) <= LENGTH[1]: yield dict(own=own(r['text']), id=str(r['uid']), text=t, context=r['title'], year=r['year'], community=community, author=r['author_no'], thread=r['context_id'], source=dict(name=r['name'], url=r['url'], license=r['license']))


def keys(rules):
    """규칙마다 꼭 나와야 하는 말. 이 말이 없는 글은 단어로 쪼개 보지 않아도 되므로 빨라진다"""
    return [[[w.strip().strip('*').lower() for w in part.split('|')] for part in rule.split('+')] for side in ('high', 'low') for rule in rules[side]]


def maybe(t, K): return any(all(any(w in t for w in part) for part in rule) for rule in K)


def gate(R):
    """낱말 → 그 낱말이 있어야만 걸릴 수 있는 안건. 안건이 많아져도 글마다 낱말만 한 번 찾아보면 되게 한다"""
    whole, head = collections.defaultdict(set), collections.defaultdict(set)
    for k, r in R.items():
        for rule in r['high'] + r['low']:
            long = [[max(w.split(), key=len) for w in part.strip().lower().split('|')] for part in rule.split('+')]
            for w in max(long, key=lambda p: (min(map(len, p)), -len(p))): (head if w.endswith('*') else whole)[w.rstrip('*')].add(k)
    cut = sorted({len(w) for w in head})
    def issues(t):
        out = set()
        for w in set(sr.words(t)):
            out |= whole.get(w, set())
            for n in cut: out |= head.get(w[:n], set())
        return out
    return issues


def _scan(job):
    path, community, R, span = job; K = {k: keys(r) for k, r in R.items()}; G = gate(R); out = []
    for p in posts(path, community, G, span):
        t = p['own'].lower().replace('’', "'"); near = [k for k in sorted(G(t)) if maybe(t, K[k])]
        if not near or HARM.search(p['text']): continue
        for k in near:
            s = sr.side(p['own'], R[k])
            if s: W = sr.words(p['own']); out.append((k, dict(p, by='rule', side=s, rule=next(x for x in R[k]['high' if s > 0 else 'low'] if sr.hit(W, x)))))
    return out


def sided(path, community, R):
    """토론 사이트 글. 제목 규칙(titles)으로 제목이 찬성 쪽 주장인지 반대 쪽 주장인지 정하고, 글쓴이가 그 제목에 찬성했는지 반대했는지를 곱한다"""
    c = sqlite3.connect('file:%s?mode=ro' % path, uri=True); c.row_factory = sqlite3.Row; T = {k: r['titles'] for k, r in R.items() if r.get('titles')}; way = {}
    for r in c.execute("""select p.uid, p.author_no, p.year, p.text, p.context_id, x.title, s.name, s.url, s.license, p.own_stance from posts p join contexts x on x.context_id = p.context_id left join sources s on s.source_id = p.source_id
          where (p.own_stance in ('support', 'oppose') or p.kind = 'opinion') and length(p.text) between ? and ?""", (LENGTH[0], LENGTH[1] * 2)):
        h = r['title'] or ''
        if h not in way: name = ' '.join(sr.words(h)); way[h] = {k: v for k, t in T.items() for v in [t.get('exact', {}).get(name) or sr.side(h, t)] if v}
        if not way[h]: continue
        t = clean(r['text']); W = sr.words(t)
        if not LENGTH[0] <= len(t) <= LENGTH[1] or HARM.search(t) or TALK.search(t): continue
        for k, v in way[h].items():
            agree = r['own_stance'] or {'yes': 'support', 'no': 'oppose'}.get(W[0])
            if not agree: continue
            s = v * (1 if agree == 'support' else -1)
            if sr.hit(W, T[k]['about']) and not any(sr.hit(W, x) for x in T[k].get('skip', ())) and sr.side(t, R[k]) != -s: yield k, dict(id=str(r['uid']), text=t, context=h, year=r['year'], community=community, author=r['author_no'], thread=r['context_id'], source=dict(name=r['name'], url=r['url'], license=r['license']), side=s, by='own_side', rule=None)


def spans(db_dir):
    """[(파일, 커뮤니티, (글 번호 시작, 끝))]. 글 5만 개씩 나눠 여러 곳에서 한꺼번에 읽는다"""
    out = []
    for c in DB:
        p = os.path.join(db_dir, '커뮤니티_%s.db' % c)
        if os.path.exists(p): a, b = sqlite3.connect('file:%s?mode=ro' % p, uri=True).execute('select min(id), max(id) from posts').fetchone(); out += [(p, c, (i, i + 50000)) for i in range(a or 0, (b or -1) + 1, 50000)]
    return out


def scan(db_dir, rules):
    """{안건: 찾은 글}"""
    out = {k: [] for k in rules}
    with multiprocessing.Pool(4) as pool:
        for got in pool.imap(_scan, [(p, c, rules, x) for p, c, x in spans(db_dir)], 1):
            for k, p in got: out[k].append(p)
    for c in SIDED:
        p = os.path.join(db_dir, 'ddo_%s.db' % c)
        if os.path.exists(p):
            for k, x in sided(p, 'debate.org', rules): out[k].append(x)
    return out


def grams(t): w = sr.words(t); return {' '.join(w[i:i + 3]) for i in range(max(1, len(w) - 2))}


def pick(found, per_side=PER_SIDE, seed=1):
    """겹치는 글과 같은 사람의 글을 빼고, 커뮤니티를 돌아가며 하나씩 고른다. 커뮤니티 글이 모자랄 때만 토론 사이트 글을 쓴다"""
    out = []; found = sorted(found, key=lambda p: (p['community'], p['id'])); random.Random(seed).shuffle(found)
    for side in (1, -1):
        who, seen, got = set(), collections.defaultdict(list), []
        for by in ('rule', 'own_side'):
            box = collections.defaultdict(list)
            for p in found:
                if p['side'] == side and p['by'] == by: box[p['community']].append(p)
            while box and len(got) < per_side:
                for c in sorted(box, key=lambda c: (len(box[c]), c)):
                    while box[c]:
                        p = box[c].pop(); g = grams(p['text']); a = (c, p['author']); near = collections.Counter(i for x in g for i in seen[x]).most_common(1)
                        if (p['author'] is not None and a in who) or any(n >= .5 * min(len(g), len(grams(got[i]['text']))) for i, n in near): continue
                        for x in g: seen[x].append(len(got))
                        who.add(a); got.append(p); break
                    if not box[c]: del box[c]
                    if len(got) >= per_side: break
        out += got
    return out


def sheet(points, n=30, seed=1):
    """쪽마다 n개를 섞은 시험지. 어느 쪽으로 골랐는지는 적지 않는다"""
    r = random.Random(seed); s = [p for k in (1, -1) for h in [[p for p in points if p['side'] == k]] for p in r.sample(h, min(n, len(h)))]; r.shuffle(s); return s


def check(points, answers):
    """answers는 {글 id: 1 찬성, -1 반대, 0 그 밖(딴 이야기, 중립, 알 수 없음)}. 맞는 비율이 PASS(50%)를 넘으면 쓴다. 쪽마다 100개를 뽑으므로 채점한 뒤에도 50개쯤 남는다"""
    out = {}
    for name, k in (('high', 1), ('low', -1)):
        a = [answers[p['id']] for p in points if p['side'] == k and p['id'] in answers]; ok = a.count(k); out[name] = dict(read=len(a), right=ok, opposite=a.count(-k), precision=round(ok / len(a), 3) if a else None, range=[round(x, 3) for x in wilson(ok, len(a))] if a else None, usable=bool(a) and ok / len(a) > PASS)
    return out


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='do', required=True)
    a = sub.add_parser('pick'); a.add_argument('db'); a.add_argument('out'); a.add_argument('--issues', required=True); a.add_argument('--per-side', type=int, default=PER_SIDE); a.add_argument('--rules', default=sr.FOLDER); a.add_argument('--seed', type=int, default=1)
    a = sub.add_parser('sheet'); a.add_argument('out'); a.add_argument('issue'); a.add_argument('to'); a.add_argument('--n', type=int, default=30)
    a = sub.add_parser('check'); a.add_argument('out'); a.add_argument('issue'); a.add_argument('answers')
    o = ap.parse_args(); load = lambda k: json.load(open(os.path.join(o.out, k + '.json'), encoding='utf-8'))
    if o.do == 'pick':
        R = {k: sr.load(k, o.rules) for k in o.issues.split(',')}; bad = [k for k, r in R.items() if not r]
        if bad: ap.error('규칙 파일이 없어요: ' + ', '.join(bad))
        os.makedirs(o.out, exist_ok=True)
        for k, f in scan(o.db, R).items():
            P = pick(f, o.per_side, o.seed); n = {s: collections.Counter(p['community'] for p in P if p['side'] == s) for s in (1, -1)}; found = {s: sum(p['side'] == s for p in f) for s in (1, -1)}
            d = dict(issue=k, topic=R[k]['topic'], rules=hashlib.sha256(json.dumps(R[k], sort_keys=True).encode()).hexdigest()[:12], found=dict(high=found[1], low=found[-1]), picked=dict(high=sum(n[1].values()), low=sum(n[-1].values())), ai_calls=0, points=[{a: b for a, b in p.items() if a not in ('author', 'thread', 'own')} for p in P])
            with open(os.path.join(o.out, k + '.json'), 'w', encoding='utf-8') as g: json.dump(d, g, ensure_ascii=False, indent=1)
            for s, name in ((1, '찬성'), (-1, '반대')): print('%s %s: 찾은 글 %d개 → %d개 뽑음 (%s)' % (k, name, found[s], sum(n[s].values()), ', '.join('%s %d' % x for x in n[s].most_common())))
    elif o.do == 'sheet':
        with open(o.to, 'w', encoding='utf-8') as g:
            for p in sheet(load(o.issue)['points'], o.n): g.write('%s\t?\t%s%s\n' % (p['id'], '[%s] ' % p['context'][:100] if p['context'] else '', p['text']))
    else:
        with open(o.answers, encoding='utf-8') as g: ans = {x[0]: int(x[1]) for x in (l.rstrip('\n').split('\t') for l in g) if len(x) > 1 and x[1] in ('1', '-1', '0')}
        print(json.dumps(check(load(o.issue)['points'], ans), ensure_ascii=False, indent=1))


if __name__ == '__main__': main()
