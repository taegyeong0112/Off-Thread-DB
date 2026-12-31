import random, unittest
import point_stats as s

AX = [{'id': 'a', 'name': '입장', 'low': '반대', 'high': '찬성'}, {'id': 'b', 'name': '말투', 'low': '온건', 'high': '공격적'}]
N = iter(range(10**6))
def P(a, b=0, group='학생', src='x', **k):
    i = next(N); return dict(dict(id=str(i), text='글 %d ' % i * 20, context='토론 %d' % i, group=group, source={'file': src, 'name': src}, scores={'a': a, 'b': b}), **k)


class T(unittest.TestCase):
    def test_groups(self):
        pts = [P(1) for _ in range(15)] + [P(-1) for _ in range(5)] + [P(None)] + [P(0, group='비학생') for _ in range(19)] + [P(1, group='미상')]
        r = s.group_stats(pts, AX[:1]); few, stu = r['axes'][0]['groups']
        self.assertEqual((r['unknown'], few['name'], few['enough'], 'mean' in few), (1, '비학생', False, False))
        self.assertEqual((stu['n'], stu['null'], stu['mean'], stu['high'], stu['levels']), (20, 1, .5, .75, [.25, 0, 0, 0, .75])); self.assertEqual(r['differences'], [])
        self.assertTrue(stu['high_range'][0] < .75 < stu['high_range'][1])
        self.assertEqual(s.group_stats([P(1, school='A'), P(1)], AX[:1], by='school')['unknown'], 1)

    def test_source_difference_is_not_group_difference(self):
        # 학생은 온건한 출처에 몰려 있을 뿐, 같은 출처 안에서는 비학생과 같다
        pts = [P(-1, src='x') for _ in range(40)] + [P(-1, group='비학생', src='x') for _ in range(10)] + [P(1, src='y') for _ in range(10)] + [P(1, group='비학생', src='y') for _ in range(40)]
        d = s.group_stats(pts, AX[:1])['differences'][0]
        self.assertAlmostEqual(abs(d['difference']), 1.2); self.assertEqual((d['same_source_difference'], d['clear']), (0, False))
        d = s.group_stats([P(-1) for _ in range(30)] + [P(1, group='비학생') for _ in range(30)], AX[:1])['differences'][0]; self.assertTrue(d['clear'])
        d = s.group_stats([P(-1, src='x') for _ in range(30)] + [P(1, group='비학생', src='y') for _ in range(30)], AX[:1])['differences'][0]; self.assertEqual((d['p'], d['clear']), (None, False))

    def test_missing(self):
        ref = [P(-1, -1, src='xy'[i % 2]) for i in range(30)] + [P(1, .5) for _ in range(30)] + [P(None)]; com = [P(1, .5) for _ in range(40)]
        r = s.missing(ref + com[:3], com, AX); g = r['region']
        self.assertEqual((g['outside'], g['comments'], g['clear'], r['outside_n'], r['unscored']['outside']), (.5, 0, True, 60, 1)); self.assertEqual(g['words'], ['반대', '온건'])
        self.assertEqual({tuple(p['scores'].values()) for p in r['posts']}, {(-1, -1)}); self.assertEqual({p['source']['file'] for p in r['posts']}, {'x', 'y'})
        r = s.missing(ref, com, AX, box=[[0, 1], [0, 1]], k=2); self.assertEqual((r['region']['comments'], r['region']['clear'], len(r['posts'])), (1, None, 2))
        self.assertIsNone(s.missing(ref, [], AX)['region']); self.assertRaises(ValueError, s.missing, ref, com, [])

    def test_reposts_and_false_alarms(self):
        same = [P(-1, text='똑같은 글이에요 ' * 10) for _ in range(5)]; self.assertEqual(len(s.pick(same, ['a'], [[-1, 0]])), 1)
        rnd, hit = random.Random(5), 0
        for _ in range(60):
            v = [[rnd.choice(s.LEVELS), rnd.choice(s.LEVELS)] for _ in range(100)]; b = s.find_box(v[:60], v[60:], 2, rounds=100); hit += bool(b and b['p'] < .05)
        self.assertLess(hit, 9)      # 차이가 없는 자료에서는 5% 안팎만 걸려야 한다


if __name__ == '__main__': unittest.main()
