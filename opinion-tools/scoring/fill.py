"""요청한 댓글 수를 추정 찬성 비율로 나눈 만큼(찬성 n·p, 반대 n·(1-p)) 채점한 댓글이 없을 때만, 모자란 쪽 글을 AI로 읽고 저장한다.
충분하면 AI를 부르지 않는다. 다음부터는 저장한 것을 바로 쓴다.

코드에서:  filler = Filler(Samples('표본 폴더'), ask, 'DB 폴더', scored_by='모델 이름', picks='안건별_찬반100')
           compare(samples, 'us', topic, axes, comments, issue='guns', filler=filler)        모자라면 채우고 다시 고른다
           filler.stock('religion', 100)                                                     댓글 100개를 요청받았을 때 모자랄 만큼만 미리 채운다
           filler.start(topic, axes)                                                         표본이 없는 안건을 새로 만든다
한 번에:   python3 fill.py plan 표본_폴더 --count 100 [--picks 안건별_찬반100]     안건마다 무엇이 모자란지만 본다(AI 없음)
           python3 fill.py run 표본_폴더 --db DB_폴더 --issues religion,drugs --count 100 --ask '명령' --by '모델 이름'     미리 채워 둔다

ask는 프롬프트를 받아 AI의 답을 돌려주는 함수다. ask가 None이면 채우지 않고 무엇이 모자란지만 알려 준다.
채운 댓글은 표본_폴더/filled/에 원문째 저장된다. 공개 레포에 올리지 않는다. 형식과 한계는 FILL.md 참고.
"""
import argparse, collections, hashlib, json, math, os, re
import numpy as np
import comparison as cm, corrected_points as cp, opinion_points as op, prepared_samples as ps, representative_comments as rc, stance_rules as sr

COMMUNITIES = [f[5:] for f in cm.FILES.values()]
HARM = dict(id='harm', name='해로움', low='혐오, 폭력, 자해를 부추기거나 개인 정보를 드러내는 말이 없다', high='그런 말이 있다')
HIT, PICK_HIT = .25, .5      # 한 번에 물을 수를 정할 때 맞는다고 보는 비율. 비슷한 말로 고른 글은 넷 중 하나, 단어 규칙으로 미리 모은 글은 절반(calibration/fill/README.md)


def rank(texts, wanted):
    """찾는 댓글(wanted)과 쓰는 말이 비슷한 순서. AI 없이 단어와 두 단어 묶음의 tf-idf로 잰다. 점수는 가장 비슷한 세 개와의 평균"""
    def grams(t): w = [x for x in re.findall(r"[a-z']+", t.lower()) if len(x) > 1]; return collections.Counter(w + [' '.join(x) for x in zip(w, w[1:])])
    if not wanted: return list(range(len(texts)))
    G, W = [grams(t) for t in texts], [grams(t) for t in wanted]; df = collections.Counter(k for g in G + W for k in g); n = len(G) + len(W)
    def unit(g): v = {k: (1 + math.log(c)) * math.log(n / df[k]) for k, c in g.items() if df[k] > 1}; s = math.sqrt(sum(x * x for x in v.values())) or 1; return {k: x / s for k, x in v.items()}
    have = collections.defaultdict(list)
    for j, g in enumerate(W):
        for k, x in unit(g).items(): have[k].append((j, x))
    S = np.zeros((len(G), len(W)))
    for i, g in enumerate(G):
        for k, x in unit(g).items():
            for j, y in have.get(k, ()): S[i, j] += x * y
    return list(np.argsort(-np.sort(S, 1)[:, -3:].mean(1), kind='stable'))


def read_picks(folder, issue):
    """pick_sides.py가 AI 없이 모아 둔 글 {글 번호: (쪽, 글)}. 찬반이 틀릴 수 있어서 채점하기 전에는 댓글 수로 세지 않고, 먼저 읽을 글로만 쓴다"""
    path = os.path.join(folder or '', issue + '.json')
    if not folder or not os.path.exists(path): return {}
    def item(p): file = ('' if p['community'] == 'debate.org' else '커뮤니티_') + p['community']; return dict(id=p['id'], text=p['text'], text_cut=False, context=p['context'], kind='post', genre='커뮤니티', group='미상', group_confidence=None, year=p['year'], lang='en', source=dict(p['source'], file=file))
    return {str(p['id']): (p['side'], item(p)) for p in op._load(path)['points']}


def _save(path, d):
    """쓰다가 멈춰도 전에 저장한 것이 깨지지 않게 다른 이름으로 쓴 뒤 바꾼다"""
    os.makedirs(os.path.dirname(path), exist_ok=True); op._save(path + '.part', d); os.replace(path + '.part', path)


class Filler:
    """max_read는 한 번 부를 때 AI가 읽는 글의 상한. 모자라도 여기서 멈추고, 다시 부르면 안 읽은 글부터 이어서 읽는다. picks는 pick_sides.py의 결과 폴더."""
    def __init__(self, samples, ask, db_dir, scored_by='AI', max_read=100, rules=sr.FOLDER, picks=None): self.picks, self._picked, self.rules, self.samples, self.ask, self.db_dir, self.scored_by, self.max_read, self._found = picks, {}, rules, samples, ask, db_dir, scored_by, max_read, {}

    def picked(self, issue):
        if issue not in self._picked: self._picked[issue] = read_picks(self.picks, issue)
        return self._picked[issue]

    def _unread(self, s, posts):
        ids, text = {str(p['id']) for p in s['points']} | set(self.samples.filled(s['issue'])['read']), {cm._plain(p) for p in s['points']}; out = []
        for p in posts:
            if str(p['id']) not in ids and cm._plain(p) not in text: ids.add(str(p['id'])); text.add(cm._plain(p)); out.append(p)
        return out

    def _candidates(self, s):
        """이 안건의 아직 안 읽은 글. DB를 훑는 일은 안건마다 한 번만 한다."""
        k = s['issue']; spec = dict(version=op.VERSION, topic=s['topic'], axes=s['axes'], options=dict(per_community=10 ** 6), **s.get('find', dict(issue=k)))
        if k not in self._found:
            try: self._found[k] = cp.find(spec, self.db_dir, COMMUNITIES, True, set(self.samples.filled(k)['read']))['items']
            except ValueError: self._found[k] = []
        return self._unread(s, [p for _, p in self.picked(k).values()] + self._found[k])

    def _order(self, issue, posts, want):
        """미리 모아 둔 그쪽 글, 단어 규칙이 그쪽이라고 한 글, 나머지, 반대쪽이라고 한 글 순서. 규칙이 없는 안건이면 그대로 둔다."""
        rules, mine = sr.load(issue, self.rules), self.picked(issue); k = _side(want)
        def place(p): s = mine.get(str(p['id']), (0,))[0]; return -2 if s == k else 2 if s else -k * sr.side(p['text'], rules) if rules else 0
        return sorted(posts, key=place) if k else posts

    def fill(self, issue, needs, same=None, max_read=None):
        """needs는 comparison 결과의 needs: [{need: 더 있어야 할 수, filters}]. same은 {입력한 축: (표본의 축, 방향)}. 돌려주는 값: 무엇을 얼마나 채웠는지"""
        s = self.samples.all[issue]; main = s['correction']['axis']; limit = max_read or self.max_read; same = same or {a['id']: (a['id'], 1) for a in s['axes']}; out = dict(read=0, added=0, calls=0, errors=0, needs=[])
        pool = self._candidates(s) if self.ask and needs else []; new, tried = [], set(); mine = self.picked(issue); waiting = self._unread(s, [p for _, p in mine.values()])
        for n in needs:
            f = n['filters']; box = {}
            for a, v in f.get('axes', {}).items():          # 표본에 없던 축은 여기서 가릴 수 없다. 채운 뒤 compare가 채점한다
                if a in same: b, d = same[a]; box[b] = sorted(x * d for x in v)
            fits = lambda p: all(cm._in(p['scores'].get(a), v) for a, v in box.items()); near = {**cm.about_source(f), **cm.about_display(f)}
            row = dict(n, found=sum(fits(p) and cm._passes(p, near) for p in new), status='no_ai', picked=sum(mine[str(p['id'])][0] == _side(box.get(main)) and cm._passes(p, near) for p in waiting)); out['needs'].append(row)
            if not self.ask: continue
            if {'tags', 'not_tags'} & set(f): row['status'] = 'needs_tags'; continue            # 이유 태그는 여기서 붙일 수 없다
            left = [p for p in pool if p['id'] not in tried and cm._passes(p, near)]; row['candidates'] = len(left)
            side = {main: box[main]} if main in box else {}; seen = [p for p in s['points'] if fits(p)]
            if len(seen) < 3: seen = [p for p in s['points'] if all(cm._in(p['scores'].get(a), v) for a, v in side.items())]      # 본보기가 모자라면 같은 쪽 댓글로
            left = self._order(issue, [left[i] for i in rank([p['text'] for p in left], [p['text'] for p in seen])], box.get(main)); row['status'] = 'filled'
            while row['found'] < n['need']:
                room = limit - out['read']
                if not left: row['status'] = 'not_in_db'; break
                if room <= 0: row['status'] = 'read_limit'; break
                k = min(room, max(10, min(40, math.ceil((n['need'] - row['found']) / (PICK_HIT if mine.get(str(left[0]['id']), (0,))[0] == _side(box.get(main)) != 0 else HIT))))); part, left = left[:k], left[k:]; tried |= {p['id'] for p in part}
                try: ans, use = cp.score_items(dict(version=op.VERSION, topic=s['topic'], axes=[*s['axes'], HARM]), part, self.ask, self.scored_by, store=self.samples.store)
                except Exception as e: row['status'], row['error'] = 'ai_error', str(e)[:200]; break
                out['read'] += len(part); out['calls'] += use['calls']; out['errors'] += use['errors']; got, read = [], {}
                for i, p in enumerate(part):
                    if i not in ans: continue                # 답을 못 받은 글은 적지 않아서 다음에 다시 물을 수 있다
                    on, v = ans[i]; harm = v and v.pop('harm', None)
                    why = 'off' if not on else 'unclear' if v.get(main) is None else 'harm' if harm is None or harm >= 0 else ''; read[str(p['id'])] = why
                    if not why: got.append(dict({a: x for a, x in p.items() if a[0] != '_'}, found_by='fill', scored_by=self.scored_by, on=True, scores=v))
                new += got; row['found'] += sum(map(fits, got)); self._keep(issue, got, read)
                if not ans: row['status'] = 'ai_error'; break
        out['added'] = len(new); return out

    def _keep(self, issue, points, read):
        """읽은 글은 모두 적는다. 찾던 쪽이 아니어도 채점한 댓글은 다음에 쓸 수 있고, 못 쓰는 글은 다시 읽지 않는다."""
        d = self.samples.filled(issue); have = {p['id'] for p in d['points']}; points = [p for p in points if p['id'] not in have]; d['points'] += points; d['read'].update(read); _save(self.samples.filled_path(issue), d)
        s = self.samples.all[issue]; have = {p['id'] for p in s['points']}; s['points'] = s['points'] + [p for p in points if p['id'] not in have]

    def compare(self, basis, topic, axes, comments=(), count=None, **how):
        r = cm.compare(self.samples, basis, topic, axes, comments, count, **how)
        if not r['needs']: return r
        same = self.samples._which(topic, axes, how.get('issue') or r['issue'], how.get('ask'), how.get('scored_by', 'AI'))[1]; done = self.fill(r['issue'], r['needs'], same)
        if done['added']: r = cm.compare(self.samples, basis, topic, axes, comments, count, **how)
        r['fill'] = done
        status = {x['status'] for x in done['needs']}
        if r['selection']['short'] and 'read_limit' in status: r['note'] += ' 이번에 읽을 수 있는 글을 다 읽어서 멈췄어요. 다시 요청하면 이어서 찾아요.'
        elif r['selection']['short'] and 'not_in_db' in status: r['note'] += ' 원문 DB까지 찾아봤지만 맞는 댓글이 모자라요(자료 부족).'
        return r

    def stock(self, issue, count, max_read=1000):
        """댓글 count개를 요청받았을 때 모자랄 만큼만 미리 채운다. 충분하면 AI를 부르지 않는다"""
        return self.fill(issue, ratio_needs(self.samples, issue, count), max_read=max_read)

    def start(self, topic, axes, issue=None, per_community=50):
        """표본이 없는 안건의 첫 표본. 중립 검색어로 찾은 글만 채점해서 비율을 추정한다. 모자란 쪽은 나중에 fill이 채운다."""
        if not self.ask: raise ValueError('새 안건을 만들려면 AI(ask)가 필요해요')
        spec = dict(version=op.VERSION, topic=topic, axes=axes, **(dict(issue=issue) if issue else {})); p = rc.setup_prompt(spec); k = self.samples.store.key('setup', self.scored_by, p); a = self.samples.store.get(k)
        if a is None: a = self.ask(p); a = a[0] if isinstance(a, tuple) else a
        spec = rc.setup(spec, a); self.samples.store.put(k, a)
        if not spec.get('correction'): raise ValueError('axes에 찬반을 나누는 축이 있어야 해요')
        raw = cp.score(dict(spec, axes=[*axes, HARM], options=dict(per_community=per_community)), self.ask, self.db_dir, self.scored_by, store=self.samples.store); main = spec['correction']['axis']; raw['points'] = [x for x in raw['points'] if x['scores'].get(main) is not None]
        for x in raw['points']:
            h = x['scores'].pop('harm')
            if h is None or h >= 0: x['hide'] = 'harm'
        have = {cp.side(x, main) for x in raw['points']}
        if not {1, -1} <= have: raise LookupError('찬성 글과 반대 글이 모두 있어야 해요. 원문 DB에 이 안건의 글이 모자라요(자료 부족).')
        key = issue or 'new-' + hashlib.sha256(json.dumps([topic, axes], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
        s = ps.prepare(raw, dict(spec, issue=key)); s['find'] = dict(issue=issue) if issue else dict(search=spec['search'])
        _save(os.path.join(self.samples.folder, 'filled', key + '.json'), s); self.samples.all[key] = s; return s


def _side(box): return 0 if not box else 1 if box[0] > 0 else -1 if box[1] < 0 else 0


def ratio_needs(samples, issue, count):
    """댓글 count개를 추정 찬성 비율대로 줄 때 모자란 수. compare(basis='us')와 똑같은 셈이고 AI를 쓰지 않는다"""
    s = samples.all[issue]; return cm.compare(samples, 'us', s['topic'], s['axes'], count=count, issue=issue)['needs']


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('what', choices=('plan', 'run')); ap.add_argument('samples'); ap.add_argument('--count', type=int, default=100, help='한 번에 요청할 댓글 수. 추정 찬성 비율로 나눠 필요한 수를 구한다'); ap.add_argument('--issues', help='쉼표로 나눈 안건. run에는 꼭 필요하다')
    ap.add_argument('--picks', help='pick_sides.py가 글을 모아 둔 폴더. 여기 있는 글부터 읽는다'); ap.add_argument('--db'); ap.add_argument('--cache'); ap.add_argument('--max-read', type=int, default=1000, help='안건마다 읽을 글의 상한'); ap.add_argument('--ask', help='프롬프트를 표준 입력으로 받는 AI 명령'); ap.add_argument('--by', help='모델 이름')
    o = ap.parse_args(); S = ps.Samples(o.samples, o.cache); total = 0
    if o.what == 'run' and not (o.issues and o.db and o.ask and o.by): ap.error('run에는 --issues, --db, --ask, --by가 모두 필요해요')
    for k in o.issues.split(',') if o.issues else sorted(S.all):
        m, run = S.all[k]['correction']['axis'], o.what == 'run'; F = Filler(S, op.command_ask(o.ask) if run else None, o.db, o.by, picks=o.picks); r = F.stock(k, o.count, o.max_read); total += sum(n['need'] for n in r['needs']); name = lambda n: {1: '찬성', -1: '반대', 0: '가운데'}[_side(n['filters']['axes'][m])]
        if run and r['needs']: print(k, ', '.join('%s %d/%d (%s)' % (name(x), x['found'], x['need'], x['status']) for x in r['needs']), '| 읽은 글 %d개, 더한 댓글 %d개' % (r['read'], r['added']))
        else: print(k, '(추정 찬성 %.0f%%)' % (100 * S.all[k]['estimate']['share']), ', '.join('%s %d개 모자람%s' % (name(n), n['need'], ', 규칙이 고른 안 읽은 글 %d개' % n['picked'] if n['picked'] else '') for n in r['needs']) or '충분함')
    if o.what == 'plan': print('모두 %d개 모자람. 충분한 안건은 AI를 부르지 않는다' % total)
