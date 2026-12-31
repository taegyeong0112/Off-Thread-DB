import glob
import json, os, sqlite3, tempfile, unittest
import opinion_points as op

AX = [{'id': 'a', 'name': 'A', 'low': '싫다', 'high': '좋다'}, {'id': 'b', 'low': '작다', 'high': '크다'}]
SPEC = {'version': op.VERSION, 'topic': '고양이', 'axes': AX, 'search': [['cat', '고양이']]}


def make_db(d):
    c = sqlite3.connect(os.path.join(d, 'ddo_시험.db'))
    c.execute('create table sources(source_id,name,url,license)'); c.execute("insert into sources values('s','출처','u','CC')")
    c.execute('create table contexts(context_id,title)'); c.execute("insert into contexts values(1,'pets')")
    c.execute('create table posts(uid,source_id,grp,grp_confidence,author_no,year,lang,kind,context_id,text)')
    for i in range(60):
        c.execute('insert into posts values(?,?,?,?,?,?,?,?,1,?)', ('u%d' % i, 's', '학생', '높음', i // 2, 2020, 'en', 'c', 'I like my cats number %d because they are very nice animals' % i))
    c.execute("insert into posts values('no','s','미상',null,999,2020,'en','c',1,'This category of concatenated strings is not about the animal')")
    c.commit(); c.close()


class T(unittest.TestCase):
    def go(self, ask, **o):
        with tempfile.TemporaryDirectory() as d:
            make_db(d); return op.run(dict(SPEC, options=dict({'max_source_share': 1}, **o)), ask, d)

    def test_run(self):
        def ask(p):
            n = sum(l.startswith('{"i"') for l in p.splitlines()); self.assertIn('싫다', p)
            return '답: ' + json.dumps([{'i': i, 'on': i != 0, 's': {'a': -0.5, 'b': None}} for i in range(n)])
        r = self.go(ask)
        self.assertEqual(r['counts']['judged'], 30)                       # 60개 글, 한 사람당 하나
        self.assertEqual((r['counts']['off_topic'], r['counts']['points']), (2, 28))
        self.assertEqual(r['counts']['null_by_axis'], {'a': 0, 'b': 28})
        self.assertEqual(r['points'][0]['scores'], {'a': -0.5, 'b': None})
        self.assertNotIn('no', [p['id'] for p in r['points']])            # category는 cat이 아니다
        self.assertFalse(any(k[0] == '_' for p in r['points'] for k in p))

    def test_bad_answers_are_not_null(self):
        r = self.go(lambda p: 'sorry'); self.assertEqual((r['counts']['failed'], r['points']), (30, []))
        ok = {'a': 0, 'b': 1}
        for s in ({'a': 2, 'b': 0}, {'a': 0}, {'a': 0, 'b': '1'}, {'a': True, 'b': 0}, {'a': 0, 'b': 0, 'c': 0}):
            good, bad = op.read_answer(json.dumps([{'i': 0, 'on': True, 's': s}, {'i': 1, 'on': True, 's': ok}, {'i': 7, 'on': True, 's': ok}]), 2, AX)
            self.assertEqual(good, {1: (True, ok)}); self.assertTrue(bad)

    def test_retry_and_repeatable(self):
        n = []
        def ask(p):
            k = sum(l.startswith('{"i"') for l in p.splitlines()); n.append(k)
            return 'x' if len(n) % 2 else json.dumps([{'i': i, 'on': True, 's': {'a': 1, 'b': 0}} for i in range(k)])
        a, b = self.go(ask, candidates=10), self.go(ask, candidates=10)
        self.assertEqual(a['counts']['failed'], 0); self.assertEqual([p['id'] for p in a['points']], [p['id'] for p in b['points']])

    def test_cache_and_partial_retry(self):
        sizes = []
        def ask(p):
            k = sum(l.startswith('{"i"') for l in p.splitlines()); sizes.append(k)
            if len(sizes) == 1: raise OSError('끊김')                      # 한 장이 실패해도 나머지는 살린다
            skip = len(sizes) == 2                                         # 한 글의 답이 빠짐
            return json.dumps([{'i': i, 'on': True, 's': {'a': 1, 'b': 0}} for i in range(int(skip), k)]), {'input_tokens': 10, 'output_tokens': 2}
        with tempfile.TemporaryDirectory() as d:
            make_db(d); s, c = dict(SPEC, options={'max_source_share': 1}), os.path.join(d, 'cache')
            a = op.run(s, ask, d, workers=1, cache=c); self.assertEqual(sizes, [25, 5, 25, 1])
            self.assertEqual((a['counts']['failed'], a['usage']['errors'], a['usage']['input_tokens']), (0, 1, 30))
            b = op.run(s, ask, d, workers=1, cache=c); self.assertEqual((len(sizes), b['usage']['reused'], b['points']), (4, 30, a['points']))
            op.run(dict(s, axes=AX[:1]), ask, d, workers=1, cache=c, tries=1); self.assertEqual(sizes[4:], [25, 5])     # 축이 바뀌면 새로 채점
            op.run(s, ask, d, scored_by='다른 AI', workers=1, cache=c, tries=1); self.assertEqual(len(sizes), 8)
            with self.assertRaises(OSError): op.run(s, lambda p: open('/없는파일'), d)

    def test_command(self):
        py = 'python3 -c "import sys,json;p=sys.stdin.read();print(json.dumps(dict(result=p.upper(),usage=dict(input_tokens=3,cache_read_input_tokens=4,output_tokens=5))))"'
        self.assertEqual(op.command_ask(py)('ab 가'), ('AB 가', {'input_tokens': 7, 'output_tokens': 5}))
        self.assertEqual(op.command_ask('cat')('plain'), 'plain')
        with self.assertRaises(RuntimeError): op.command_ask('false')('x')

    def test_long_text_shows_the_match(self):
        with tempfile.TemporaryDirectory() as d:
            make_db(d); c = sqlite3.connect(os.path.join(d, 'ddo_시험.db')); c.execute('delete from posts')
            c.execute("insert into posts values('long','s','미상',null,1,2020,'en','c',1,?)", ('x \n\n ' * 2000 + 'my cat ' + 'y ' * 3000,)); c.commit(); c.close()
            it = op.find(SPEC, d)['items'][0]
        self.assertTrue(it['text_cut']); self.assertIn('my cat', it['text']); self.assertIn('my cat', op._view(it))

    def test_search_more_fills_after_search(self):
        with tempfile.TemporaryDirectory() as d:
            make_db(d); s = dict(SPEC, search=[['category']], search_more=[[['cat']], [['cats']]], options={'max_source_share': 1, 'candidates': 5})
            f = op.find(s, d)
        self.assertEqual(f['items'][0]['id'], 'no'); self.assertEqual((len(f['items']), f['matched']), (5, 61))
        self.assertEqual(len({i['id'] for i in f['items']}), 5)

    def test_reposted_body_counts_once(self):
        with tempfile.TemporaryDirectory() as d:
            make_db(d); c = sqlite3.connect(glob.glob(d + '/*.db')[0])
            row = c.execute('select * from posts limit 1').fetchone(); cols = [x[1] for x in c.execute('pragma table_info(posts)')]
            body = 'zebra ' + 'the same long paragraph about rules and rights in class ' * 3
            for i, head in enumerate(['First greeting here. ', 'A quite different opening line. ']):
                r = dict(zip(cols, row), uid='rep%d' % i, text=head * 8 + body, author_no=None)
                if 'id' in r: r['id'] = 900 + i
                c.execute('insert into posts values(%s)' % ','.join('?' * len(cols)), [r[k] for k in cols])
            c.commit(); c.close()
            f = op.find(dict(SPEC, search=[['zebra']], options={'max_source_share': 1}), d)
        self.assertEqual((f['matched'], len(f['items'])), (2, 1))

    def test_bad_spec(self):
        for bad in ({'version': 'x'}, {'topic': ' '}, {'axes': []}, {'axes': [AX[0], AX[0]]}, {'search': []}):
            with self.assertRaises(ValueError): op.check_spec(dict(SPEC, **bad))


if __name__ == '__main__': unittest.main()
