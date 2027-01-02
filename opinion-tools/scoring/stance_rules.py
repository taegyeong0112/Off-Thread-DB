"""단어와 단어 조합으로 찬성 글과 반대 글 후보를 고른다. 코드는 하나이고, 안건을 더할 때는 stance_rules/안건.json 하나만 더한다.

  {"issue": "guns", "topic": "...", "high": [찬성 규칙], "low": [반대 규칙], "drop": [이 말이 있으면 고르지 않는 규칙],
   "titles": {"high": [], "low": [], "drop": [], "about": "gun*|firearm*"}}       titles는 토론 제목용: high는 '이 제목에 찬성하면 안건에 찬성'인 제목, about은 글에 꼭 있어야 하는 말, skip은 있으면 빼는 말

규칙 한 줄은 '+'로 나눈 부분이 모두 GAP 단어 안에 모여 있으면 맞는다(순서는 상관없다). '|'는 이 가운데 하나, '*'는 뒤에 무엇이 붙어도 된다는 뜻.
  "ban + assault weapon*|ar-15*"
'>'는 이 순서로 바로 이어진다는 뜻이다(사이에 NEXT 단어까지). "ban > assault weapon*"은 "assault weapon ban"에 맞지 않는다. 대상의 이름이 흔한 말일 때 쓴다.
바로 앞에 부정하는 말(not, don't, against 등)이 있으면 맞지 않은 것으로 본다. 찬성 규칙과 반대 규칙에 모두 걸린 글은 고르지 않는다.
비꼬는 글이나 남의 말을 옮긴 글은 거르지 못하므로, 쓰기 전에 measure()로 찬반을 아는 글에서 맞는 비율을 재야 한다.
규칙은 AI에게 안건마다 한 번만 쓰게 할 수 있다: draft_prompt()로 묻고 read_draft()로 검사한다.
"""
import functools, json, os, re
from point_stats import wilson

GAP, BEFORE, NEXT = 12, 3, 3
NO = {'not', 'no', 'never', "don't", "doesn't", "didn't", "won't", "can't", "shouldn't", "isn't", "aren't", 'against', 'oppose', 'opposes', 'opposed', 'stop', 'without', 'anti'}
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stance_rules')


def load(issue, folder=FOLDER):
    """안건의 규칙. 없으면 None"""
    p = os.path.join(folder, issue + '.json')
    if not os.path.exists(p): return None
    with open(p, encoding='utf-8') as f: return check(json.load(f))


def check(r):
    for k in ('high', 'low', 'drop'):
        v = r.get(k, [])
        if not isinstance(v, list) or any(not isinstance(x, str) or any(not p.strip() or any(not w.strip(' *') for w in p.split('|')) for p in re.split('[+>]', x)) for x in v): raise ValueError('%s 규칙이 잘못됐어요: %r' % (k, v))
    if 'titles' in r: check(dict(r['titles'], about=None)); assert r['titles']['about'].strip(' |*'), 'titles에는 about이 있어야 해요'
    if not r.get('high') or not r.get('low'): raise ValueError('찬성 규칙(high)과 반대 규칙(low)이 모두 있어야 해요')
    return r


@functools.lru_cache(maxsize=None)
def _parts(rule): return [[[[w.lower() for w in x.split()] for x in step.split('|')] for step in part.split('>')] for part in rule.split('+')]


def words(text): return re.findall(r"[a-z0-9]+(?:['-][a-z0-9]+)*", text.lower().replace('’', "'"))


def _same(w, want): return w.startswith(want[:-1]) if want[-1] == '*' else w == want


def _where(W):
    """낱말 → 나온 자리들. 글마다 한 번만 만든다"""
    at = {}
    for i, w in enumerate(W): at.setdefault(w, []).append(i)
    return at


def _at(W, part, at):
    out = []
    for p in part:
        start = at.get(p[0], ()) if p[0][-1] != '*' else [i for w, v in at.items() if w.startswith(p[0][:-1]) for i in v]
        out += [(i, i + len(p)) for i in start if i + len(p) <= len(W) and all(_same(a, b) for a, b in zip(W[i + 1:], p[1:]))]
    return out


def _chain(W, part, at):
    """'가 > 나'처럼 이어진 말의 자리들. 앞말이 끝나고 NEXT 단어 안에서 뒷말이 시작해야 하고, 사이에 부정하는 말이 있으면 안 된다"""
    out = _at(W, part[0], at)
    for step in part[1:]:
        if not out: break
        after = _at(W, step, at); out = [(a, d) for a, b in out for c, d in after if 0 <= c - b <= NEXT and not NO & set(W[b:c])]
    return out


def hit(W, rule, at=None):
    """규칙에 맞는 자리가 있는가. 첫 부분이 나온 곳 둘레에서 나머지를 찾는다."""
    at = at or _where(W); found = []
    for p in _parts(rule):
        x = _chain(W, p, at)
        if not x: return False
        found.append(x)
    first, *rest = found
    for a, b in first:
        near = [[x for x in r if x[1] <= a + GAP + (b - a) and x[0] >= b - GAP - (b - a) and (x[1] <= a or x[0] >= b)] for r in rest]
        start = min([a] + [min(r)[0] for r in near if r])
        if all(near) and not NO & set(W[max(0, start - BEFORE):start]): return True
    return False


def side(text, rules):
    """1 찬성 쪽(high), -1 반대 쪽(low), 0 모름"""
    W = words(text); at = _where(W); any_ = lambda k: any(hit(W, x, at) for x in rules.get(k, ()))
    return 0 if any_('drop') else int(any_('high')) - int(any_('low'))


def measure(rules, known):
    """known은 [(글, 1 찬성 / -1 반대 / 그 밖은 0이나 None)]. 쪽마다 규칙이 고른 수, 그 가운데 맞은 수와 정반대인 수, 맞는 비율의 95% 범위"""
    out = {}
    for name, k in (('high', 1), ('low', -1)):
        h = [y for t, y in known if side(t, rules) == k]; n, ok = len(h), h.count(k); out[name] = dict(picked=n, right=ok, opposite=h.count(-k), precision=round(ok / n, 3) if n else None, range=[round(x, 3) for x in wilson(ok, n)] if n else None, all_on_this_side=sum(y == k for _, y in known))
    return out


def draft_prompt(topic, low, high):
    return ('미국 커뮤니티의 영어 글에서 아래 안건의 찬성 글과 반대 글을 단어 조합으로 골라낼 규칙을 쓴다.\n\n안건: %s\nhigh = %s\nlow = %s\n\n'
            "- 규칙 한 줄은 '+'로 나눈 부분이 모두 %d단어 안에 있으면 맞는다. 순서는 상관없다. '|'는 이 가운데 하나, '*'는 뒤에 무엇이 붙어도 된다.\n"
            "- '>'로 나누면 이 순서로 바로 이어져야 맞는다. 안건 이름이 흔한 말이면 '>'를 쓴다.\n"
            '- 그쪽 사람만 쓰는 표현을 쓴다. 안건 이름처럼 양쪽이 다 쓰는 말만으로 규칙을 만들지 않는다. 한쪽에 5~15줄.\n'
            '- drop에는 안건과 상관없는 글이 자주 걸리게 하는 말을 적는다. 없으면 [].\n'
            'JSON 객체만 답한다. 예: {"high": ["ban + assault weapon*|ar-15*"], "low": ["shall not be infringed"], "drop": []}') % (topic, high, low, GAP)


def read_draft(text, issue, topic):
    try: r = json.loads(text[text.find('{'):text.rfind('}') + 1])
    except ValueError: raise ValueError('AI의 규칙 답이 JSON이 아니에요')
    return check(dict(issue=issue, topic=topic, high=r.get('high'), low=r.get('low'), drop=r.get('drop') or []))
