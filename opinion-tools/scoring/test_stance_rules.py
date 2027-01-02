"""지어낸 글로 확인한다. 실행: python3 test_stance_rules.py"""
import glob, os
import stance_rules as sr
R = sr.check(dict(issue='x', topic='t', high=['ban + assault weapon*|ar-15*', 'need + gun control'], low=["shall not be infringed", "gun control + doesn't work"], drop=['video game']))


def test_side():
    for t, k in (('Ban assault weapons now', 1), ('They should BAN the AR-15s', 1), ('do not ban assault weapons', 0), ('ban books. ' + 'word ' * 20 + 'assault weapons', 0), ('The right shall not be infringed', -1),
                 ('Gun control doesn’t work', -1), ('we need gun control but gun control doesn\'t work', 0), ('ban assault weapons in this video game', 0), ('nice weather', 0)): assert sr.side(t, R) == k, (t, k)


def test_measure():
    m = sr.measure(R, [('ban assault weapons', 1), ('ban assault weapons, they said', -1), ('we need gun control', None), ('shall not be infringed', -1), ('nothing here', -1)])
    assert m['high'] == dict(m['high'], picked=3, right=1, opposite=1, all_on_this_side=1) and m['low']['precision'] == 1 and m['low']['all_on_this_side'] == 3


def test_bad_rules():
    for bad in (dict(high=['a'], low=[]), dict(high='a', low=['b']), dict(high=['a + '], low=['b']), dict(high=['a|'], low=['b'])):
        try: sr.check(bad)
        except ValueError: continue
        raise AssertionError(bad)
    assert sr.read_draft('답: {"high": ["a"], "low": ["b"]}', 'x', 't')['drop'] == [] and sr.load('없는 안건') is None


def test_order():
    """'>'는 순서와 거리를 본다"""
    R = dict(high=['should > ban > hunting'], low=['hunting > is fine'])
    assert sr.side('We should ban all hunting', R) == 1 and sr.side('a hunting ban should fail', R) == 0
    assert sr.side('hunting, as far as I know, is fine', R) == 0 and sr.side('hunting is fine', R) == -1
    assert sr.side('we should not ban hunting', R) == 0


def test_made_rules():
    """make_rules.py 표와 저장된 규칙 파일이 같은가"""
    import make_rules as m, inspect
    for k in m.ISSUES:
        r = sr.load(k); assert r['issue'] == k and r['high'] and r['low'] and r['topic'] == m.ISSUES[k][0], k


def test_files():
    for p in glob.glob(os.path.join(sr.FOLDER, '*.json')): r = sr.load(os.path.basename(p)[:-5]); assert r['issue'] == os.path.basename(p)[:-5] and r['topic']


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
