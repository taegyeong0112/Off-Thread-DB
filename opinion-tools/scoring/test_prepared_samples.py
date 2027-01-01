"""지어낸 댓글로 확인한다. 실행: python3 test_prepared_samples.py"""
import json, os, tempfile
import corrected_points as cp, opinion_points as op, prepared_samples as ps
A = [dict(id='stance', name='입장', low='반대', high='찬성'), dict(id='aggression', name='공격성', low='온건', high='공격적')]
SPEC = dict(issue='guns', topic='총기 규제', axes=A, correction=dict(axis='stance')); F = '커뮤니티_블루스카이'


def pt(i, s, a=0, **k): return dict(id='%03d' % i, text='지어낸 댓글 %d ' % i * 10, context=None, source=dict(file=F), group='미상', scores=dict(stance=s, aggression=a), **k)


RAW = dict(scored_by='시험', points=[pt(i, 1, -1) for i in range(30)] + [pt(100 + i, -1, 1) for i in range(3)] + [pt(150, -1, hide='harmful')] + [pt(200 + i, 0) for i in range(4)])
EXTRA = [pt(300 + i, -1, 1) for i in range(30)]


def folder(extra=EXTRA):
    d = tempfile.mkdtemp(); s = ps.prepare(RAW, SPEC, extra); op._save(os.path.join(d, 'guns.json'), s); return d, s


def no_ai(p): raise AssertionError('AI를 부르면 안 된다')


def test_extra_only_for_picking():
    a, b = ps.prepare(RAW, SPEC), ps.prepare(RAW, SPEC, EXTRA)
    assert a['base'] == b['base'] and a['estimate'] == b['estimate'] and a['base']['cells']['b'] == (30, 34)      # 숨긴 댓글도 셀 때는 들어간다
    assert all(p['id'] != '150' and 'hide' not in p for p in b['points']) and ps.room(b) > ps.room(a)


def test_stats_only_change_the_ratio():
    a = ps.prepare(RAW, SPEC); c = {k: list(v) for k, v in a['base']['cells'].items()}; c['b'] = [60, 90]; b = ps.prepare(RAW, SPEC, EXTRA, c)
    assert b['base']['cells']['b'] == (60, 90) and b['estimate']['share'] < a['estimate']['share'] and len(b['points']) == len(a['points']) + len(EXTRA)
    for bad in ({**c, 'b': [5, 90]}, {**c, 'b': [60, 61]}, {'b': [60, 90]}):
        try: ps.prepare(RAW, SPEC, (), bad); assert False
        except ValueError: pass


def test_on_is_kept():
    s = ps.prepare(dict(RAW, points=[*RAW['points'], pt(400, None), pt(401, None, on=True)]), SPEC, EXTRA); on = {p['id']: p.get('on') for p in s['points']}
    assert on.pop('400') is None and set(on.values()) == {True}                     # 찬반을 모르고 on도 없던 점만 비워 둔다
    try: ps.prepare(dict(RAW, points=[*RAW['points'], pt(402, 1, on=False)]), SPEC); assert False
    except ValueError: pass


def test_serve_without_ai():
    d, s = folder(); S = ps.Samples(d)
    for n in (5, 20, 40):
        r = S.serve('총기 규제', A, n, no_ai); v = [cp.side(p, 'stance') for p in r['points']]; z = v.count(0)
        assert len(v) == n and abs(z / n - 4 / 38) <= .5 / n + 1e-9 and abs(v.count(1) - s['estimate']['share'] * (n - z)) <= .5
        assert all(p['on'] is True for p in r['points']) and set(r['points'][0]['scores']) == {'stance', 'aggression'} and r['correction']['corrected_axes'] == ['stance'] and r['usage']['calls'] == 0
    r = S.serve('총기 규제', A, 500, no_ai); assert r['selection']['short'] and r['selection']['selected'] == r['selection']['most'] == ps.room(s)
    r = S.serve('아무 말', [A[1]], 20, no_ai, issue='guns'); assert set(r['points'][0]['scores']) == {'aggression'} and r['correction']['corrected_axes'] == []
    plus = sum(p['scores']['aggression'] == -1 for p in r['points']); assert plus == r['correction']['counts_after']['b'][0]              # 찬반 축을 안 보여 줘도 비율은 맞춘다


def test_unscored_axis_stays_null():
    d = tempfile.mkdtemp(); blank = lambda ps_: [dict(p, scores=dict(stance=p['scores']['stance'], aggression=None)) for p in ps_]
    op._save(os.path.join(d, 'guns.json'), ps.prepare(dict(RAW, points=blank(RAW['points'])), SPEC, blank(EXTRA)))                     # 입장만 있고 나머지 축은 채점 전
    r = ps.Samples(d).serve('총기 규제', A, 20, no_ai); assert len(r['points']) == 20 and r['counts']['null_by_axis'] == {'stance': 0, 'aggression': 20}
    assert all(p['scores']['aggression'] is None for p in r['points'])


def test_turned_and_new_axis():
    d, s = folder(); S = ps.Samples(d, os.path.join(d, 'c.db')); ax = [dict(id='view', low='규제하자', high='풀자'), dict(id='tone', low='차분', high='격앙')]; calls = []
    def ask(p):
        calls.append(p)
        if '준비한 안건' in p: return '{"issue": "guns", "axes": {"view": ["stance", -1], "tone": null}}'
        assert 'view' not in p; n = p[p.rindex('답한다: '):].count('"글":'); return json.dumps([[i, .5] for i in range(n)])
    a = S.serve('총을 더 막아야 하나', ax, 20, ask); assert a['usage']['asked'] == len(s['points']) and {p['scores']['tone'] for p in a['points']} == {.5}
    v = [cp.side(p, 'view') for p in a['points']]; assert abs(v.count(-1) - s['estimate']['share'] * (20 - v.count(0))) <= .5 and a['correction']['corrected_axes'] == ['view']
    n = len(calls); b = S.serve('총을 더 막아야 하나', ax, 30, ask); assert len(calls) == n and b['usage']['calls'] == 0 and len(b['points']) == 30    # 두 번째는 묻지 않는다


def test_bad_answers():
    d, _ = folder(); S = ps.Samples(d); ax = [dict(id='x', low='a', high='b')]
    for bad in ('몰라요', '{"issue": "없는안건"}', '{"issue": "guns", "axes": {"x": ["없는축", 1]}}', '{"issue": "guns", "axes": {"x": ["stance", 0]}}', '{"issue": null}'):
        try: S.serve('다른 안건', ax, 5, lambda p: bad)
        except ValueError: continue
        assert False, bad
    try: S.serve('다른 안건', ax, 5)
    except ValueError: return
    assert False


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
