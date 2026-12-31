"""opinion_points.py가 만든 점으로 집단별 통계를 내고, 댓글창에 빠진 의견을 골라 준다. 표준 라이브러리만 쓴다.

python3 point_stats.py groups points.json [더.json ...] --by group
python3 point_stats.py missing points.json comments.json [--axes stance,aggression,evidence] [--only group=학생]
코드에서는 group_stats(점목록, 축목록, by)와 missing(점목록, 댓글점목록, 축목록)를 부른다.
"""
import argparse, json, math, random, re
from itertools import product

MIN_N = 20          # 이보다 적은 집단은 비율을 내지 않고 '자료 부족'으로 둔다
ROUNDS = 1000
LEVELS = (-1, -.5, 0, .5, 1)


def value(p, key):
    """집단 열쇠. group, genre, year, school 같은 점의 값이나 source.file처럼 점으로 이은 이름."""
    for k in key.split('.'): p = p.get(k) if isinstance(p, dict) else None
    return p


def wilson(k, n, z=1.96):
    """비율의 95% 범위. 표본이 작아도 0~1을 벗어나지 않는다."""
    c, w = (k + z * z / 2) / (n + z * z), z / (n + z * z) * math.sqrt(k * (n - k) / n + z * z / 4)
    return [max(0, c - w), min(1, c + w)]


def group_stats(points, axes, by='group', skip=('미상', None, ''), min_n=MIN_N, rounds=ROUNDS, seed=1):
    """축마다 집단별 분포와 두 집단씩의 차이. 신분을 모르는 글(skip)은 통계에서 빼고 개수만 적는다."""
    names = sorted({value(p, by) for p in points} - set(skip), key=str)
    out = dict(by=by, unknown=sum(value(p, by) in skip for p in points), min_n=min_n, axes=[], differences=[],
               note='모아 둔 글의 통계이며 그 집단 전체의 여론이 아니에요.')
    for a in axes:
        rows = []
        for g in names:
            mine = [p['scores'].get(a['id']) for p in points if value(p, by) == g]; v = [x for x in mine if x is not None]; n = len(v)
            row = dict(name=g, n=n, null=len(mine) - n, enough=n >= min_n)
            if row['enough']:
                lo, hi = sum(x < 0 for x in v), sum(x > 0 for x in v)
                row.update(mean=sum(v) / n, low=lo / n, middle=(n - lo - hi) / n, high=hi / n, low_range=wilson(lo, n), high_range=wilson(hi, n),
                           levels=[sum(min(LEVELS, key=lambda l: abs(l - x)) == l for x in v) / n for l in LEVELS])
            rows.append(row)
        out['axes'].append(dict(id=a['id'], name=a.get('name', a['id']), low=a['low'], high=a['high'], groups=rows))
        ok = [r['name'] for r in rows if r['enough']]
        for i, g in enumerate(ok):
            for h in ok[i + 1:]: out['differences'].append(_difference(points, a, by, g, h, rounds, seed))
    # 여러 번 비교하면 우연히 하나쯤 걸리므로 확률을 비교 횟수에 맞춰 올린다(Holm)
    top = 0
    todo = sorted((d for d in out['differences'] if d['p'] is not None), key=lambda d: d['p'])
    for i, d in enumerate(todo): top = max(top, min(1, d['p'] * (len(todo) - i))); d['p_adjusted'] = top
    for d in out['differences']: d['clear'] = d.get('p_adjusted', 1) < .05
    return out


def _difference(points, a, by, g, h, rounds, seed):
    """평균 차이를 같은 출처 안에서만 비교한다. 출처마다 말투가 달라서, 그냥 비교하면 출처 차이가 집단 차이로 보인다."""
    S, every = {}, {g: [], h: []}
    for p in points:
        k, x = value(p, by), p['scores'].get(a['id'])
        if k in (g, h) and x is not None: S.setdefault(value(p, 'source.file'), []).append((k == h, x)); every[k].append(x)
    S = [s for s in S.values() if len({k for k, _ in s}) == 2]
    mean = lambda v: sum(v) / len(v)
    def gap(S):
        t = w = 0
        for s in S:
            m = [x for k, x in s if k]; n = [x for k, x in s if not k]; q = len(m) * len(n) / len(s); t += q * (mean(m) - mean(n)); w += q
        return t / w
    d = dict(axis=a['id'], groups=[g, h], difference=mean(every[h]) - mean(every[g]), same_source_n=sum(map(len, S)), same_source_difference=None, p=None)
    if d['same_source_n'] < 2 * MIN_N: return d      # 한 출처 안에 두 집단이 함께 있는 글이 모자라면 판단하지 않는다
    real, r, hit = gap(S), random.Random(seed), 0
    for _ in range(rounds):
        T = []
        for s in S:
            k = [q for q, _ in s]; r.shuffle(k); T.append(list(zip(k, [x for _, x in s])))
        hit += abs(gap(T)) >= abs(real) - 1e-9
    return dict(d, same_source_difference=real, p=(hit + 1) / (rounds + 1))


def _scored(points, ids): return [(p, [p['scores'][i] for i in ids]) for p in points if all(p['scores'].get(i) is not None for i in ids)]
def _in(box, v): return all(l <= x <= h for (l, h), x in zip(box, v))


def find_box(ref, com, dims, rounds=ROUNDS, seed=7):
    """바깥 글의 비율이 댓글 비율보다 가장 많이 높은 구역(댓글은 그 절반 미만). ref와 com은 점수 목록의 목록."""
    R = [(l, l + w) for l in LEVELS[:-1] for w in (.5, 1) if l + w <= 1]; B = list(product(R, repeat=dims)); V = ref + com; n, m = len(ref), len(com)
    if not n or not m: return None
    # 같은 점수의 글은 늘 같이 움직이니 점수 조합마다 한 번만 센다
    kinds = sorted(set(map(tuple, V))); at = {k: i for i, k in enumerate(kinds)}; who = [at[tuple(v)] for v in V]; boxes = [[i for i, k in enumerate(kinds) if _in(b, k)] for b in B]
    uniq = {}                                          # 담긴 글이 똑같은 구역은 가장 작은 것 하나만
    for b, i in sorted(zip(B, boxes), key=lambda t: sum(h - l for l, h in t[0])): i and uniq.setdefault(tuple(i), b)
    uniq = list(uniq.items())
    def best(order):
        c, r = [0] * len(kinds), [0] * len(kinds)
        for j, i in enumerate(order): (r if j < n else c)[i] += 1
        top = (0, None)
        for ks, b in uniq:
            x, y = sum(r[k] for k in ks) / n, sum(c[k] for k in ks) / m
            if y < x / 2 and x - y > top[0] + 1e-9: top = (x - y, b, x, y)
        return top
    top = best(who)
    if top[1] is None: return None
    rnd, hit, mix = random.Random(seed), 0, who[:]
    for _ in range(rounds): rnd.shuffle(mix); hit += best(mix)[0] >= top[0] - 1e-9
    return dict(box=[list(b) for b in top[1]], outside=top[2], comments=top[3], p=(hit + 1) / (rounds + 1))


def pick(points, ids, box, k=5):
    """구역의 대표 글. 그 구역에서 흔한 점수 조합을 먼저, 되도록 다른 출처와 다른 토론에서, 읽기 좋은 길이로 고른다."""
    S = [(p, tuple(v)) for p, v in _scored(points, ids) if _in(box, v)]; often = {}
    for _, v in S: often[v] = often.get(v, 0) + 1
    S.sort(key=lambda t: (not 60 <= len(t[0]['text']) <= 700, -often[t[1]], str(t[0]['id'])))
    out, src, ctx, text = [], {}, set(), set()
    while S and len(out) < k:
        p, v = min(S, key=lambda t: (t[0].get('context') in ctx, src.get(value(t[0], 'source.file'), 0)))      # 같으면 앞 순서
        S = [t for t in S if t[0] is not p]; key = re.sub(r'\W+', '', p['text'])[:120].lower()
        if key in text: continue
        text.add(key); ctx.add(p.get('context')); f = value(p, 'source.file'); src[f] = src.get(f, 0) + 1; out.append(p)
    return out


def describe(axes, box):
    """구역을 말로. 0점이 들어간 구역은 '가운데'라고 밝힌다."""
    return [a['high'] if l > 0 else '가운데~' + a['high'] if l == 0 else a['low'] if h < 0 else a['low'] + '~가운데' if h == 0 else a.get('name', a['id']) + ' 가운데쯤' for a, (l, h) in zip(axes, box)]


def missing(ref, comments, axes, k=5, box=None, rounds=ROUNDS):
    """댓글창에 드문 의견과 그 대표 글. box를 주면(화면에서 고른 구역) 찾지 않고 그 구역의 글을 고른다. 축은 3개까지."""
    if not 1 <= len(axes) <= 3: raise ValueError('축은 1개에서 3개까지 골라 주세요')
    ids, own = [a['id'] for a in axes], {p['id'] for p in comments}; talk = {p['context'] for p in comments if p.get('context')}
    ref = [p for p in ref if p['id'] not in own and p.get('context') not in talk]      # 같은 댓글창끼리 비교하지 않게
    R, C = [v for _, v in _scored(ref, ids)], [v for _, v in _scored(comments, ids)]
    out = dict(axes=ids, outside_n=len(R), comments_n=len(C), unscored=dict(outside=len(ref) - len(R), comments=len(comments) - len(C)), region=None, posts=[])
    if box:
        if len(box) != len(ids): raise ValueError('구역의 축 개수가 달라요')
        f = lambda V: sum(_in(box, v) for v in V) / len(V) if V else None
        found = dict(box=box, outside=f(R), comments=f(C), p=None)
    else: found = find_box(R, C, len(ids), rounds)
    if not found: return out
    found.update(words=describe(axes, found['box']), clear=None if found['p'] is None else found['p'] < .05)
    return dict(out, region=found, posts=pick(ref, ids, found['box'], k))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('groups'); a.add_argument('points', nargs='+'); a.add_argument('--by', default='group')
    a = sub.add_parser('missing'); a.add_argument('points'); a.add_argument('comments'); a.add_argument('--axes'); a.add_argument('--only', help='예: group=학생'); a.add_argument('-k', type=int, default=5)
    for x in sub.choices.values(): x.add_argument('-o', '--out')
    o = ap.parse_args()
    def load(p):
        with open(p, encoding='utf-8') as f: return json.load(f)
    if o.cmd == 'groups':
        D = [load(p) for p in o.points]
        if any(d['axes'] != D[0]['axes'] or d['topic'] != D[0]['topic'] for d in D): raise SystemExit('주제와 축이 같은 파일끼리만 합칠 수 있어요')
        r = dict(topic=D[0]['topic'], **group_stats(list({p['id']: p for d in D for p in d['points']}.values()), D[0]['axes'], o.by))
        print(r['topic'], '| 집단을 모르는 글 %d개는 뺌' % r['unknown'])
        for x in r['axes']:
            print('\n%s (%s ↔ %s)' % (x['name'], x['low'], x['high']))
            for g in x['groups']: print('  %s: %s' % (g['name'], '%d개, %s %.0f%%, 가운데 %.0f%%, %s %.0f%%' % (g['n'], x['low'], 100 * g['low'], 100 * g['middle'], x['high'], 100 * g['high']) if g['enough'] else '자료 부족 (%d개)' % g['n']))
            for d in r['differences']:
                if d['axis'] == x['id']: print('  %s - %s 평균 차이 %+.2f, %s' % (d['groups'][1], d['groups'][0], d['difference'], '같은 출처 안에서는 %+.2f (우연일 확률 %.0f%%)' % (d['same_source_difference'], 100 * d['p_adjusted']) if d['p'] else '같은 출처 안에서 비교할 글이 모자람'))
    else:
        d, c = load(o.points), load(o.comments)
        if d['axes'] != c['axes']: raise SystemExit('점과 댓글의 축이 달라요. 같은 축으로 채점해 주세요')
        ids = o.axes.split(',') if o.axes else [a['id'] for a in d['axes'][:3]]; axes = [next(a for a in d['axes'] if a['id'] == i) for i in ids]; P = d['points']
        if o.only: key, v = o.only.split('=', 1); P = [p for p in P if str(value(p, key)) == v]
        r = missing(P, c['points'], axes, o.k); g = r['region']; print('바깥 글 %d개, 댓글 %d개' % (r['outside_n'], r['comments_n']))
        print('적은 의견: %s | 바깥 %.0f%%, 댓글 %.0f%% | 우연일 확률 %.1f%%%s' % (' + '.join(g['words']), 100 * g['outside'], 100 * g['comments'], 100 * g['p'], '' if g['clear'] else ' (확실하지 않음)') if g else '뚜렷하게 적은 구역이 없어요')
        for p in r['posts']: print('-', re.sub(r'\s+', ' ', p['text'])[:160], '|', p['source']['name'])
    if o.out:
        with open(o.out, 'w', encoding='utf-8') as f: json.dump(r, f, ensure_ascii=False, indent=1)


if __name__ == '__main__': main()
