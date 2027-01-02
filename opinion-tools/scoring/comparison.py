"""댓글창 옆에 놓을 비교 여론을 고른다. 비교 기준 하나를 정하고, 그 위에 필터를 원하는 만큼 겹친다.

비교 기준(basis)
  us         추정한 미국 전반의 분포
  lacking    이 댓글창에 있기는 하지만 바깥보다 훨씬 적은 의견
  absent     이 댓글창에 하나도 없는 의견
  community  커뮤니티 하나하나의 분포

필터(filters). 적은 것을 모두 만족하는 댓글만 남는다
  axes       {'stance': 'low', 'aggression': [-1, 0]}   low / middle / high 또는 [가장 작은 점수, 가장 큰 점수]
  side       'same' | 'opposite'                        댓글창 다수와 같은 편 / 반대편
  tags, not_tags                                        이유 태그. 글과 댓글에 tags가 있을 때만
  community, not_community                              'bluesky' | 'hackernews' | 'nostr' | 'reddit' | 'lemmy'
  years      [2026, 2026]      group  ['학생']      length  [0, 200]

코드에서:  compare(Samples('표본 폴더'), 'absent', topic, axes, comments, issue='guns', filters={'axes': {'emotion': 'low'}})
한 번에:   python3 comparison.py absent 댓글.json 결과.json --samples 폴더 --issue guns --filters '{"side": "opposite"}'
형식, 계산법, 한계는 COMPARISON.md 참고. 결과에는 댓글 원문이 있으니 공개 레포에 올리지 않는다.
"""
import argparse, itertools, json, math, re, time
import numpy as np
import corrected_points as cp, opinion_points as op, prepared_samples as ps, representative_comments as rc

BASES = ('us', 'lacking', 'absent', 'community')
PRESETS = {'calm_opposite': {'side': 'opposite', 'axes': {'aggression': [-1, -.5], 'evidence': [0, 1]}}}      # 자주 쓰는 필터 조합에 붙인 이름
FILES = {'bluesky': '커뮤니티_블루스카이', 'hackernews': '커뮤니티_해커뉴스_사회이슈', 'nostr': '커뮤니티_노스트르', 'reddit': '커뮤니티_레딧', 'lemmy': '커뮤니티_레미'}
PARTS = {'low': (-1, -.5), 'middle': (0, 0), 'high': (.5, 1)}
TONE = {'low': (-1, -.5), 'not_high': (-1, 0), 'not_low': (0, 1), 'high': (.5, 1)}      # 입장이 아닌 축의 칸. 0점 하나만의 칸은 채점하는 쪽의 버릇에 너무 좌우돼서 두지 않는다
MAX_EXTRA = 2       # 의견 하나는 입장 + 다른 축 최대 두 개로 적는다. 더 잘게 나누면 말로 옮기기 어렵다
MIN_OUTSIDE = .05   # 바깥에서도 5%가 안 되는 의견은 댓글창에 없어도 알리지 않는다
MIN_NEUTRAL = 10    # 한쪽의 중립 검색어 글이 이보다 적으면, 찬반 표현으로 더 찾은 글까지 넣어 축 분포를 잰다
MIN_SIDE = 10       # 바깥 글이 이보다 적은 쪽은 입장만 보고, 다른 축으로 더 나누지 않는다
MIN_COUNTED = 20    # 찬반이 드러난 글이 이보다 적은 범위는 비율을 낼 수 없는 '자료 부족'으로 본다
ROUNDS, ALPHA = 2000, .05


# ---------- 필터 ----------

def _range(v, what, names=()):
    if isinstance(v, str) and v in names: return names[v]
    if isinstance(v, (list, tuple)) and len(v) == 2 and all(type(x) in (int, float) for x in v) and v[0] <= v[1]: return tuple(v)
    raise ValueError('%s 필터가 잘못됐어요: %r' % (what, v))


def check_filters(filters, axes, preset=None):
    """이름 붙은 조합과 직접 고른 필터를 합쳐 검사한다. 같은 칸을 둘 다 적으면 직접 고른 쪽을 쓴다."""
    if preset and preset not in PRESETS: raise ValueError('모르는 조합이에요: %r. 쓸 수 있는 조합: %s' % (preset, ', '.join(PRESETS)))
    base, f = PRESETS.get(preset, {}), dict(filters or {}); out = {k: v for k, v in {**base, **f, 'axes': {**base.get('axes', {}), **f.get('axes', {})}}.items() if v not in (None, [], {}, '')}
    bad = set(out) - {'axes', 'side', 'tags', 'not_tags', 'community', 'not_community', 'years', 'group', 'length'}
    if bad: raise ValueError('모르는 필터예요: %s' % sorted(bad))
    ids = {a['id'] for a in axes}; miss = set(out.get('axes', {})) - ids
    if miss: raise ValueError('필터에 쓴 축이 axes에 없어요: %s' % sorted(miss))
    if 'axes' in out: out['axes'] = {k: list(_range(v, k, PARTS)) for k, v in out['axes'].items()}
    for k in ('years', 'length'):
        if k in out: out[k] = list(_range(out[k], k))
    for k in ('tags', 'not_tags', 'community', 'not_community', 'group'):
        if isinstance(out.get(k), str): out[k] = [out[k]]
    for k in ('community', 'not_community'):
        if set(out.get(k, ())) - set(FILES): raise ValueError('모르는 커뮤니티예요: %s. 쓸 수 있는 값: %s' % (sorted(set(out[k]) - set(FILES)), ', '.join(FILES)))
    if out.get('side') not in (None, 'same', 'opposite'): raise ValueError("side는 'same'이나 'opposite'여야 해요")
    return out


def _in(x, r): return None if x is None else r[0] - 1e-9 <= x <= r[1] + 1e-9


def about_opinion(f, main, majority):
    """의견을 가리는 필터: 이름 -> 함수(글) -> True / False / None(알 수 없음). 댓글창의 댓글에도 똑같이 쓴다."""
    out = {'axes.' + a: (lambda p, a=a, r=r: _in(p['scores'].get(a), r)) for a, r in f.get('axes', {}).items()}
    if 'side' in f: want = majority if f['side'] == 'same' else -majority; out['side'] = lambda p: cp.side(p, main) == want
    if 'tags' in f: out['tags'] = lambda p: None if p.get('tags') is None else bool(set(f['tags']) & set(p['tags']))
    if 'not_tags' in f: out['not_tags'] = lambda p: None if p.get('tags') is None else not set(f['not_tags']) & set(p['tags'])
    return out


def about_source(f):
    """바깥 글의 범위를 정하는 필터. 댓글창의 댓글에는 쓰지 않는다. 걸면 '바깥' 자체가 바뀐다."""
    out = {}
    if 'community' in f: out['community'] = lambda p: p['source']['file'] in [FILES[c] for c in f['community']]
    if 'not_community' in f: out['not_community'] = lambda p: p['source']['file'] not in [FILES[c] for c in f['not_community']]
    if 'years' in f: out['years'] = lambda p: _in(p.get('year'), f['years'])
    if 'group' in f: out['group'] = lambda p: None if p.get('group') in (None, '미상') else p['group'] in f['group']
    return out


def about_display(f):
    """보여 줄 글만 가리는 필터. 비율 계산에는 영향을 주지 않는다."""
    return {'length': lambda p: _in(len(p['text']), f['length'])} if 'length' in f else {}


def _passes(p, tests): return all(t(p) for t in tests.values())


def _steps(points, *groups):
    """필터를 하나씩 걸 때 남는 수. 화면에서 어느 필터가 많이 줄였는지 보여 줄 수 있다."""
    out, left = [], points
    for name, t in (x for g in groups for x in g.items()):
        v = [t(p) for p in left]; left = [p for p, x in zip(left, v) if x]; out.append(dict(filter=name, left=len(left), unknown=v.count(None)))
    return left, out


# ---------- 바깥의 분포 ----------

def weights(points, main, share, neutral):
    """바깥 글의 무게. 찬성 : 반대는 share, 가운데는 neutral만큼이 되고 같은 쪽 안에서는 같다.
    찬반 표현으로 더 찾은 글(found_by)은 말투가 달라서, 중립 검색어로 찾은 글이 넉넉한 쪽에서는 무게를 0으로 둔다."""
    s = np.array([cp.side(p, main) for p in points], int); plain = np.array([not p.get('found_by') for p in points], bool); own = np.array([p.get('found_by') != 'fill' for p in points], bool)
    if {1, -1} <= set(s[own].tolist()): s = np.where(own, s, 9)                     # fill.py가 모자란 쪽만 골라 채운 글은 분포를 재는 데 쓰지 않는다
    n = {k: int((s == k).sum()) for k in (1, -1, 0)}
    z = neutral if n[0] else 0; goal = {1: (1 - z) * share, -1: (1 - z) * (1 - share), 0: z}; w = np.zeros(len(points))
    for k in (1, -1, 0):
        if goal[k] and not n[k]: raise LookupError('바깥 글에 한쪽 의견이 없어서 비교할 수 없어요.')
        use = (s == k) & plain if ((s == k) & plain).sum() >= MIN_NEUTRAL else s == k
        if use.any(): w[use] = goal[k] / use.sum()
    return w


def ratio(sample, flip, points, f, main):
    """바깥의 찬성 비율을 어디서 가져오는가. 글의 범위를 정하는 필터가 없을 때만 추정한 미국 여론이다."""
    z = sample['base']['neutral']
    if not about_source(f):
        e = sample['estimate'] if sample['code'] == rc.CODE else cp.estimate(sample['base']['cells'], sample, sample['base'].get('vector'))
        if flip: e = dict(e, share=1 - e['share'], low=1 - e['high'], high=1 - e['low'])
        return dict(source='us_estimate', share=e['share'], low=e['low'], high=e['high'], n=None), z
    if not {'years', 'group'} & set(f):                 # 커뮤니티만 고르면 통계용으로 센 수를 그대로 쓸 수 있다
        files = {p['source']['file'] for p in points if p.get('found_by') != 'fill'} or {p['source']['file'] for p in points}; c = [sample['base']['cells'][cp.COMMUNITY[name[5:]]] for name in files if name[5:] in cp.COMMUNITY]; yes, n = sum(x[0] for x in c), sum(x[1] for x in c); source = 'community_posts'
        if flip: yes = n - yes
    else:
        s = [cp.side(p, main) for p in points if not p.get('found_by')]; yes, n, source = s.count(1), s.count(1) + s.count(-1), 'sample_posts'
    return dict(source=source, share=round(yes / n, 3) if n else None, low=None, high=None, n=n), z


def split(count, yes, neutral):
    """count개를 {찬성, 반대, 가운데}로 나눈 수. representative_comments.quota와 같은 셈"""
    c = int(count * neutral + .5); a = int((count - c) * yes + .5); return {1: a, -1: count - c - a, 0: c}


def draw(points, w, main, ids, count):
    """무게로 정한 찬반 비율을 지키며 count개를 고른다. 모자라면 적게 준다. 돌려주는 값: 고른 글, {쪽: 더 있어야 할 수}"""
    s = np.array([cp.side(p, main) for p in points], int); t = {k: float(w[s == k].sum()) for k in (1, -1, 0)}; total = sum(t.values())
    if not total: w = np.ones(len(points)); t = {k: float((s == k).sum()) for k in (1, -1, 0)}; total = len(points)       # 더 찾은 글만 남은 경우
    if not total: return [], {}
    sided = t[1] + t[-1]; yes, z = t[1] / sided if sided else 0, t[0] / total; need = rc.quota(dict(points=points, base=dict(neutral=z)), main, yes, count)
    more = {k: n - int((s == k).sum()) for k, n in (split(count, yes, min(z, int((s == 0).sum()) / max(1, count))) if sided else {0: count}).items()}
    return [p for k, n in zip((1, -1, 0), need) if n for p in rc.match([q for q in points if cp.side(q, main) == k], n, ids)], {k: n for k, n in more.items() if n > 0}


# ---------- 부족한 의견과 없는 의견 ----------

def regions(axes, main):
    """살펴볼 구역 {축: 칸 이름}. 입장 칸은 늘 정해져 있고 단순한 구역이 앞에 온다."""
    rest = [a['id'] for a in axes if a['id'] != main]
    return [dict(zip((main, *ids), (side, *cut))) for n in range(min(MAX_EXTRA, len(rest)) + 1) for ids in itertools.combinations(rest, n) for side in PARTS for cut in itertools.product(TONE, repeat=n)]


def _part(box, a): return PARTS[box[a]] if a == next(iter(box)) else TONE[box[a]]


def _masks(points, boxes, tests):
    """글 x 구역: (구역과 필터에 모두 드는가, 그것을 판단할 값이 다 있는가)"""
    def row(p):
        t = [f(p) for f in tests.values()]
        for b in boxes:
            v = t + [_in(p['scores'].get(a), _part(b, a)) for a in b]; yield (all(v), None not in v)
    m = np.array([list(row(p)) for p in points], float).reshape(len(points), len(boxes), 2); return m[..., 0], m[..., 1]


def _shares(w, c, outside, inside):
    """(바깥 비율, 댓글창 비율, 구역 안 댓글 수, 판단한 댓글 수). w와 c는 회차 x 글"""
    known = w @ outside[1]; k, m = c @ inside[0], c @ inside[1]
    return np.divide(w @ outside[0], known, out=np.zeros_like(known), where=known > 1e-9), np.divide(k, m, out=np.ones_like(m), where=m > 0), k, m


def _score(x, y, k, m, basis):
    """바깥 비율대로인데 이만큼 적게 나오기가 얼마나 어려운지(이항분포의 로그가능도비). 기준에 안 맞는 구역은 0"""
    ok = (x >= MIN_OUTSIDE) & (m > 0) & (y < x / 2) & ((k == 0) if basis == 'absent' else (k > 0)); x, y = np.clip(x, 1e-9, 1 - 1e-9), np.clip(y, 1e-12, 1 - 1e-9)
    return np.where(ok, m * (y * np.log(y / x) + (1 - y) * np.log((1 - y) / (1 - x))), 0)


def scan(outside, comments, axes, main, rate, neutral, basis, tests=None, limit=3, rounds=ROUNDS, seed=1):
    """드문 구역을 드문 정도가 큰 순서로 찾는다. 겹치는 구역은 앞의 것만 남긴다.
    chance는 댓글창이 바깥에서 아무렇게나 뽑은 것일 때, 모든 구역을 통틀어 이만큼 비어 보이는 곳이 하나라도 나올 확률이다."""
    tests, more = tests or {}, [p for p in outside if p.get('found_by') == 'fill']; outside = [p for p in outside if p.get('found_by') != 'fill']      # 채운 글이 들어와도 판정은 바뀌지 않는다
    boxes = regions([a for a in axes if a['id'] == main or 'axes.' + a['id'] not in tests], main)        # 필터를 건 축은 필터가 구역을 정한다
    mo, mc = _masks(outside, boxes, tests), _masks(comments, boxes, tests); w = weights(outside, main, rate['share'], neutral); all_ = np.ones((1, len(comments)))
    x, y, k, m = (v[0] for v in _shares(w[None], all_, mo, mc)); s = np.array([cp.side(p, main) for p in outside])
    enough = {name: ((s == side) & (w > 0)).sum() >= MIN_SIDE for name, side in (('low', -1), ('middle', 0), ('high', 1))}; ok = np.array([len(b) == 1 or enough[b[main]] for b in boxes])
    real = _score(x, y, k, m, basis) * ok
    if not real.any(): return []
    rng = np.random.default_rng(seed); fake = rng.multinomial(len(comments), w / w.sum(), size=rounds).astype(float); again = np.zeros((rounds, len(outside)))
    for side in (1, -1, 0):                              # 바깥 글도 몇십 개뿐이라, 같은 쪽 안에서 다시 뽑아 그 흔들림까지 넣는다
        i = np.flatnonzero((s == side) & (w > 0))
        if len(i): again[:, i] = rng.multinomial(len(i), np.full(len(i), 1 / len(i)), size=rounds) * w[i]
    if rate.get('n'):                                    # 센 글로 낸 비율은 그 수만큼 흔들린다. 추정한 미국 비율의 흔들림은 any_ratio로 따로 본다
        new = np.clip(rng.binomial(rate['n'], rate['share'], size=rounds) / rate['n'], .5 / rate['n'], 1 - .5 / rate['n'])
        for side, g in ((1, new / max(rate['share'], 1e-9)), (-1, (1 - new) / max(1 - rate['share'], 1e-9))): again[:, s == side] *= g[:, None]
    top = np.sort((_score(*_shares(again, fake, mo, mo), basis) * ok).max(1))
    ends = [_shares(weights(outside, main, rate[e], neutral)[None], all_, mo, mc)[0][0] for e in ('low', 'high')] if rate.get('low') is not None else None
    out, used = [], np.zeros(len(outside), bool)
    for i in np.argsort(-np.round(real, 9), kind='stable'):
        if not real[i] or len(out) == limit: break
        mine = mo[0][:, i] > 0
        if (mine & used).any(): continue
        used |= mine; p = (rounds - np.searchsorted(top, real[i] - 1e-9) + 1) / (rounds + 1); b = boxes[i]
        out.append(dict(box={a['id']: list(_part(b, a['id'])) if a['id'] in b else [-1, 1] for a in axes}, words=words(axes, b), outside=round(float(x[i]), 3), comments=round(float(y[i]), 3), count=int(k[i]), of=int(m[i]),
                        expected=round(float(x[i] * m[i]), 1), chance=round(float(p), 4), clear=bool(p < ALPHA), any_ratio=None if ends is None else bool(min(e[i] for e in ends) > 2 * y[i]), _points=[q for q, h in zip(outside, mine) if h] + [q for q in more if all(t(q) for t in tests.values()) and all(_in(q['scores'].get(a), _part(b, a)) for a in b)]))
    return out


def words(axes, box):
    """구역을 말로. 예: ['반대', '근거 수준: 가운데~근거 제시']"""
    first, by, out = next(iter(box)), {a['id']: a for a in axes}, []
    for i, part in box.items():
        a = by[i]; t = {'low': a['low'], 'high': a['high'], 'middle': '가운데', 'not_high': a['low'] + '~가운데', 'not_low': '가운데~' + a['high']}[part]
        out.append(t if i == first else '%s: %s' % (a.get('name', i), t))
    return out


def deal(found, count, unlimited=False):
    """고를 댓글 수를 뚜렷한 구역에 나눈다. 바깥과의 차이가 클수록 많이, 댓글이 있는 만큼만(unlimited면 얼마든지 있다고 본다)"""
    got = [0] * len(found)
    for _ in range(count):
        free = [i for i, r in enumerate(found) if unlimited or got[i] < len(r['_points'])]
        if not free: break
        got[max(free, key=lambda i: (found[i]['outside'] - found[i]['comments']) / (2 * got[i] + 1))] += 1
    return got


# ---------- 입력한 댓글과 전체 흐름 ----------

def _plain(p): return re.sub(r'\W+', '', p['text']).lower()


def read_comments(comments, topic, axes, ask, scored_by, store):
    """점수가 없는 댓글만 AI로 채점한다. 답을 못 받은 댓글은 '없다'의 근거로 쓰지 않고 수만 적는다."""
    ids = [a['id'] for a in axes]; C = [dict(p) for p in comments]; todo = [p for p in C if p.get('on') is not False and not set(ids) <= set(p.get('scores') or {})]; use, failed = dict(reused=0, asked=0, calls=0, errors=0), 0
    if todo:
        if not ask: raise ValueError('축 점수가 없는 댓글이 있어서 AI(ask)가 필요해요: %d개' % len(todo))
        ans, use = cp.score_items(dict(version=op.VERSION, topic=topic, axes=axes), todo, ask, scored_by, store=store)
        for i, p in enumerate(todo):
            p.update(on=ans[i][0], scores=ans[i][1] or {}) if i in ans else p.update(on=False, scores={}); failed += i not in ans
    return C, failed, use


def majority_of(talk, main):
    """댓글창의 다수. clear는 동전 던지기로는 나오기 어려운 차이인지(양쪽 이항검정 5%)"""
    s = [cp.side(p, main) for p in talk]; a, b = s.count(1), s.count(-1); n = a + b
    p = min(1, 2 * sum(math.comb(n, i) for i in range(max(a, b), n + 1)) / 2 ** n) if n else 1
    return dict(side=(a > b) - (a < b), high=a, low=b, clear=p < ALPHA)


def compare(samples, basis, topic, axes, comments=(), count=None, filters=None, preset=None, issue=None, ask=None, scored_by='AI', limit=3, rounds=ROUNDS, filler=None):
    """comments는 화면에 나온 댓글 [{id, text, context, on, scores, tags}]. scores가 없으면 ask로 채점한다. count를 안 주면 의견을 밝힌 댓글 수만큼 고른다.
    filler(fill.Filler)를 주면 모자란 댓글을 원문 DB에서 찾아 채점하고 다시 고른다. 안 주면 무엇이 모자란지만 needs에 적는다."""
    t0 = time.time()
    if filler: return filler.compare(basis, topic, axes, comments, count, filters=filters, preset=preset, issue=issue, ask=ask, scored_by=scored_by, limit=limit, rounds=rounds)
    if basis not in BASES: raise ValueError('모르는 비교 기준이에요: %r. 쓸 수 있는 기준: %s' % (basis, ', '.join(BASES)))
    f = check_filters(filters, axes, preset); got = samples.scored(topic, axes, ask, issue, scored_by)
    if not got: raise ValueError('미리 채점한 표본이 없는 안건이에요. prepared_samples.prepare로 표본을 먼저 만들어 주세요')
    s, pts, same, use = got; ids = [a['id'] for a in axes]; main = next((a for a, v in same.items() if v[0] == s['correction']['axis']), None)
    if main is None: raise ValueError('axes에 찬반을 나누는 축이 있어야 해요')
    need = basis in ('lacking', 'absent') or 'side' in f
    if need and not comments: raise ValueError('이 기준이나 필터에는 댓글창의 댓글(comments)이 필요해요')
    C, failed, used = read_comments(comments, topic, axes, ask, scored_by, samples.store) if need else ([dict(p) for p in comments], 0, {}); talk = [p for p in C if p.get('on') is not False and (p.get('scores') or {}).get(main) is not None]
    own, text, ctx = {str(p.get('id')) for p in C}, {_plain(p) for p in C}, {p['context'] for p in C if p.get('context')}
    pool = [dict(p, scores={a: p['scores'][a] for a in ids}) for p in pts if p['scores'][main] is not None and str(p['id']) not in own and _plain(p) not in text and p.get('context') not in ctx]   # 이 댓글창의 글은 바깥에서 뺀다
    big = majority_of(talk, main) if need else None; want = (len(talk) if need else len(C)) if count is None else count
    r = dict(version=op.VERSION, basis=basis, issue=s['issue'], topic=topic, axes=axes, scored_by=s['scored_by'], filters=f, preset=preset, is_us_estimate=False, ratio=None, regions=[], unsure=[], communities=[], majority=big, points=[], needs=[], fill=None)
    try: chosen, steps, r['note'] = _choose(r, s, same[main][1] < 0, pool, talk, axes, main, f, want, limit, rounds)
    except LookupError as e: chosen, steps, r['note'] = [], [], e.args[0]
    yes, no = (sum(cp.side(p, main) == k for p in chosen) for k in (1, -1))
    r.update(points=chosen, selected_share=round(yes / (yes + no), 3) if yes + no else None, left=dict(pool=len(pool), after=steps[-1]['left'] if steps else len(pool), steps=steps), selection=dict(requested=want, selected=len(chosen), short=len(chosen) < want),
             counts=dict(comments=len(C), opinions=len(talk) if need else None, failed=failed), usage=dict({k: use[k] + used.get(k, 0) for k in ('reused', 'asked', 'calls', 'errors')}, seconds=round(time.time() - t0, 3)))
    return r


def _choose(r, s, flip, pool, talk, axes, main, f, want, limit, rounds):
    """기준에 맞게 댓글을 고르고 r의 ratio, regions, communities를 채운다. 돌려주는 값: 고른 댓글, 필터마다 남은 수, 설명"""
    basis, ids, src, show = r['basis'], [a['id'] for a in axes], about_source(f), about_display(f)
    if 'side' in f and not r['majority']['side']: raise LookupError('댓글창의 찬성과 반대가 같은 수라서 같은 편과 반대편을 나눌 수 없어요.')
    say = about_opinion(f, main, (r['majority'] or {}).get('side')); left, steps = _steps(pool, src, say, show); outside = [p for p in pool if _passes(p, src)]
    lo_hi = {1: PARTS['high'], -1: PARTS['low'], 0: PARTS['middle']}

    def need(n, box=None, side=None, community=None):
        """모자란 댓글을 필터 모양으로 적는다. fill.py가 그대로 읽는다."""
        g = {k: v for k, v in f.items() if k not in ('axes', 'side')}; ax = dict(f.get('axes', {})); side = side if side is not None or 'side' not in f else r['majority']['side'] * (1 if f['side'] == 'same' else -1)
        for a, v in [*(box or {}).items()] + ([(main, lo_hi[side])] if side is not None else []):
            if tuple(v) != (-1, 1): ax[a] = [max(v[0], ax.get(a, v)[0]), min(v[1], ax.get(a, v)[1])]
        if community: g.pop('not_community', None); g['community'] = [community]
        if n > 0 and all(x <= y for x, y in ax.values()): r['needs'].append(dict(need=int(n), filters=dict(g, **({'axes': ax} if ax else {}))))

    if not left and basis in ('us', 'community'): need(want)
    if not left: return [], steps, '필터에 맞는 댓글이 없어요. 필터를 줄여 주세요.'
    if basis == 'community':
        names = {v: k for k, v in FILES.items()}; files = sorted({p['source']['file'] for p in outside} & set(names)); picked = []      # 토론 사이트처럼 비율을 세지 않는 곳에서 채운 글은 뺀다
        for i, file in enumerate(files):
            mine = [p for p in outside if p['source']['file'] == file]; rate, z = ratio(s, flip, mine, dict({k: f[k] for k in ('years', 'group') if k in f}, community=[names[file]]), main); rows = [p for p in mine if _passes(p, {**say, **show})]
            try: w = weights(mine, main, .5 if rate['share'] is None else rate['share'], z); known = rate['share'] is not None
            except LookupError: w, known = np.ones(len(mine)), False   # 센 글에는 있지만 표본에는 한쪽이 없는 커뮤니티. 있는 글만 준다
            keep = {p['id'] for p in rows}; part, more = draw(rows, np.array([x for p, x in zip(mine, w) if p['id'] in keep]), main, ids, want // len(files) + (i < want % len(files))); picked += part
            for k, n in more.items(): need(n, side=k if known else None, community=names[file])
            r['communities'].append(dict(community=names[file], share=rate['share'], n=rate['n'], enough=rate['n'] >= MIN_COUNTED, left=len(rows), selected=len(part)))
        return picked, steps, '커뮤니티마다 그곳 글의 찬반 비율을 따랐어요. 미국 전반의 비율이 아니에요.'
    rate, z = ratio(s, flip, outside, f, main); r['ratio'], picked = rate, []
    if basis == 'us' and rate['source'] != 'us_estimate' and rate['n'] < MIN_COUNTED:
        need(want - len(left)); return rc.match(left, want, ids), steps, '고른 범위에 찬반이 드러난 글이 %d개뿐이라 비율을 낼 수 없어요(자료 부족). 비율과 상관없이 맞는 댓글만 보여 줘요.' % rate['n']
    if rate['source'] != 'us_estimate' and rate['n'] < MIN_COUNTED: raise LookupError('고른 범위에 찬반이 드러난 글이 %d개뿐이라 비율을 낼 수 없어요(자료 부족).' % rate['n'])
    if basis == 'us':
        w = weights(outside, main, rate['share'], z); keep = {p['id'] for p in left}; r['is_us_estimate'] = not src and not say
        note = '찬반 비율을 추정한 미국 여론에 맞췄어요. 다른 축은 모은 커뮤니티 댓글의 점수 그대로예요.' if r['is_us_estimate'] else '필터를 걸어서 고른 댓글의 찬반 비율은 더 이상 미국 전반의 추정이 아니에요.'
        picked, more = draw(left, np.array([x for p, x in zip(outside, w) if p['id'] in keep]), main, ids, want)
        for k, n in more.items(): need(n, side=k)
        return picked, steps, note
    if not talk: raise LookupError('의견을 밝힌 댓글이 없어서 비교할 수 없어요.')
    found = []
    if say and basis == 'absent':                        # 구역 전체가 없으면 그 안의 필터에 맞는 의견도 없다. 그래서 필터 없이 먼저 찾는다
        found = [dict(x, judged_on='region') for x in scan(outside, talk, axes, main, rate, z, basis, None, limit, rounds) if 2 * x['chance'] < ALPHA and any(_passes(p, say) for p in x['_points'])]
    if not found: found = [dict(x, judged_on='region_and_filters' if say else 'region') for x in scan(outside, talk, axes, main, rate, z, basis, say, limit, rounds)]
    for x in found:
        if say and basis == 'absent': x['chance'] = min(1, round(2 * x['chance'], 4)); x['clear'] = x['chance'] < ALPHA      # 두 번 찾아봤으니 확률도 두 배로 적는다
        x['_points'] = [p for p in x['_points'] if _passes(p, {**say, **show})]; x['available'] = len(x['_points'])
        if x['judged_on'] == 'region_and_filters':
            for a, v in f.get('axes', {}).items(): x['box'][a] = [max(v[0], x['box'][a][0]), min(v[1], x['box'][a][1])]
    yes, no = [x for x in found if x['clear']], [x for x in found if not x['clear']]
    for x, n in zip(yes, deal(yes, want, True)): need(n - len(x['_points']), box=x['box'])
    for i, (x, n) in enumerate(zip(yes, deal(yes, want))): picked += [dict(p, region=i) for p in rc.match(x['_points'], n, ids)] if n else []
    for x in found: del x['_points']
    r.update(regions=yes, unsure=no); what = '추정한 미국 여론의 찬반 비율에 맞춘 커뮤니티 댓글' if rate['source'] == 'us_estimate' else '필터로 고른 범위의 커뮤니티 댓글'
    return picked, steps, '바깥은 %s이에요.' % what if yes else '뚜렷한 구역이 없어요. 빠진 의견이 없다는 뜻이 아니라, 댓글 %d개로는 우연과 구분할 수 없다는 뜻이에요.' % len(talk)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('basis', choices=BASES); ap.add_argument('comments', help='topic, axes, points가 있는 댓글 파일'); ap.add_argument('out'); ap.add_argument('--samples', required=True)
    ap.add_argument('--issue'); ap.add_argument('--count', type=int); ap.add_argument('--filters', type=json.loads, help='JSON'); ap.add_argument('--preset', choices=PRESETS); ap.add_argument('--cache'); ap.add_argument('--ask', default=op.ASK); ap.add_argument('--by', default='claude -p (sonnet)')
    o = ap.parse_args(); d = op._load(o.comments)
    r = compare(ps.Samples(o.samples, o.cache), o.basis, d['topic'], d['axes'], d['points'], o.count, o.filters, o.preset, o.issue or d.get('issue'), op.command_ask(o.ask), o.by); op._save(o.out, r)
    for x in r['regions']: print('%s | 바깥 %.0f%%, 이 댓글창 %d/%d개 (우연일 확률 %.1f%%)' % (' + '.join(x['words']), 100 * x['outside'], x['count'], x['of'], 100 * x['chance']))
    print(r['note'], '| 필터 뒤 남은 댓글 %d개, 고른 댓글 %d개' % (r['left']['after'], len(r['points'])))
