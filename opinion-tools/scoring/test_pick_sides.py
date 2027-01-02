"""지어낸 글로 확인한다. 실행: python3 test_pick_sides.py"""
import collections, json, os, sqlite3, subprocess, sys, tempfile
import pick_sides as pk, stance_rules as sr
R = dict(issue='zoo', topic='동물원을 없애야 하는가?', high=['close + the zoos|all zoos'], low=['zoos + should stay|protect animals'], drop=['video game'],
         titles=dict(high=['zoos + banned|closed'], low=['zoos + kept|stay'], drop=['not'], about='zoo*|animal*', skip=['not sure']))


def community(d, texts, name='블루스카이', author=None):
    c = sqlite3.connect(os.path.join(d, '커뮤니티_%s.db' % name)); c.executescript('create table sources(source_id,name,url,license);create table contexts(context_id,title);create table posts(id integer primary key,uid,author_no,year,text,context_id,source_id,lang);create table post_meta(post_id integer primary key,bot_label,link_share,repeat_n);')
    for i, t in enumerate(texts): c.execute('insert into posts values(?,?,?,2026,?,1,1,?)', (i + 1, name + str(i), author or i, t, 'en')); c.execute('insert into post_meta values(?,0,0,1)', (i + 1,))
    c.commit(); c.close()


def debates(d, rows):
    c = sqlite3.connect(os.path.join(d, 'ddo_토론글.db')); c.executescript('create table sources(source_id,name,url,license);create table contexts(context_id integer primary key,title);create table posts(id integer primary key,uid,author_no,year,text,context_id,source_id,lang,own_stance,kind);')
    for i, (h, s, t) in enumerate(rows): c.execute('insert into contexts values(?,?)', (i, h)); c.execute("insert into posts values(?,?,?,2012,?,?,1,'en',?,'debate_turn')", (i, 'd%d' % i, i, t, i, s))
    c.commit(); c.close()


WORD = 'apple bread chair dance eagle flame grape house igloo jelly kite lemon'.split()
say = lambda s, i: s + ' ' + ' '.join('%s%d' % (w, i) for w in WORD)      # 첫머리만 같고 나머지는 모두 다른 글


def test_rules_first_then_own_side():
    d = tempfile.mkdtemp(); community(d, [say('close the zoos now', i) for i in range(6)] + [say('zoos should stay open', i) for i in range(2)] + ['> close the zoos now you say, that is silly talk', 'do not close the zoos, they are really fine', 'close the zoos in this video game please, thanks'])
    debates(d, [('Zoos should be closed', 'oppose', say('the animals live well there', 21)), ('Zoos should be kept', 'support', say('children love animals a lot', 22)), ('Zoos should be closed', 'support', say('animals suffer behind the bars', 23)), ('Zoos should not be closed', 'support', say('animals live well in there', 24)),
                ('Zoos should be closed', 'oppose', 'My opponent forfeited the round about animals, good luck'), ('Zoos should be closed', 'oppose', say('I am not sure about the animals', 25)), ('Zoos should be closed', 'oppose', say('no word on that topic here', 26))])
    F = pk.scan(d, {'zoo': R})['zoo']; n = collections.Counter((p['side'], p['by']) for p in F); assert n == {(1, 'rule'): 6, (-1, 'rule'): 2, (1, 'own_side'): 1, (-1, 'own_side'): 2}, n
    P = pk.pick(F, 4); by = [p['by'] for p in P if p['side'] == -1]; assert len([p for p in P if p['side'] == 1]) == 4 and all(p['by'] == 'rule' for p in P if p['side'] == 1) and by == ['rule', 'rule', 'own_side', 'own_side']     # 커뮤니티 글이 충분하면 토론 사이트 글을 쓰지 않는다


def test_no_copies_one_per_person_mixed():
    p = lambda i, c, a, t: dict(id=str(i), community=c, author=a, text=t, side=1, by='rule'); base = 'close the zoos because every animal deserves a free life'
    assert len(pk.pick([p(1, 'a', 1, base), p(2, 'b', 2, base + ' now')])) == 1 and len(pk.pick([p(1, 'a', 1, say('x', 1)), p(2, 'a', 1, say('totally different', 7))])) == 1
    P = pk.pick([p(i, 'a', i, ' '.join('a%d%s' % (i, w) for w in WORD)) for i in range(50)] + [p(100 + i, 'b', i, ' '.join('b%d%s' % (i, w) for w in WORD)) for i in range(5)], 10); assert collections.Counter(x['community'] for x in P) == dict(a=5, b=5)


def test_long_posts_only_when_short():
    P = [dict(id=str(i), text=' '.join('w%d_%d' % (i, j) for j in range(n)), author=i, community='debate.org', side=1, by='own_side') for i, n in [(i, 20) for i in range(5)] + [(i, 150) for i in range(5, 9)]]
    assert all(len(p['text']) <= pk.LENGTH[1] for p in pk.pick(P, 5)) and len(pk.pick(P, 5)) == 5 and len(pk.pick(P, 7)) == 7


def test_gate_loses_nothing():
    G = pk.gate({'zoo': R, 'b': dict(R, high=['ban + circus*'], low=['keep the tent'])}); assert G('please close those zoos') == {'zoo'} and G('ban all circuses') == {'b'} and not G('nice weather')
    for t in ('close the zoos', 'zoos should stay', 'all zoos must close'): assert not sr.side(t, R) or 'zoo' in G(t)


def test_harm():
    for t in ('people like that should be shot', 'write me at someone@example.com', 'call 555-123-4567'): assert pk.HARM.search(t)
    assert not pk.HARM.search('guns should be banned in 2026')


def test_sheet_and_check():
    P = [dict(id=str(i), side=1 if i < 40 else -1, text='t%d' % i, context=None) for i in range(50)]; S = pk.sheet(P, 30); assert len(S) == 40 and S != sorted(S, key=lambda p: -p['side'])
    a = {p['id']: p['side'] for p in S}; c = pk.check(P, a); assert c['high']['usable'] and c['low']['read'] == 10
    for p in [p for p in S if p['side'] == 1][:20]: a[p['id']] = -1
    c = pk.check(P, a); assert c['high']['opposite'] == 20 and not c['high']['usable'] and c['low']['usable'] and not pk.check(P, {})['high']['usable']


def test_command():
    d, rules, out = tempfile.mkdtemp(), tempfile.mkdtemp(), tempfile.mkdtemp(); community(d, [say('close the zoos now', i) for i in range(6)]); json.dump(R, open(os.path.join(rules, 'zoo.json'), 'w'))
    run = lambda *a: subprocess.run([sys.executable, 'pick_sides.py', *a], check=True, capture_output=True, text=True).stdout; run('pick', d, out, '--issues', 'zoo', '--per-side', '5', '--rules', rules); r = json.load(open(os.path.join(out, 'zoo.json'), encoding='utf-8'))
    assert r['picked'] == dict(high=5, low=0) and r['ai_calls'] == 0 and 'scores' not in r['points'][0] and 'author' not in r['points'][0]
    s = os.path.join(out, 's.txt'); run('sheet', out, 'zoo', s); t = open(s, encoding='utf-8').read(); assert t.count('\t?\t') == 5; open(s, 'w', encoding='utf-8').write(t.replace('\t?\t', '\t1\t')); assert json.loads(run('check', out, 'zoo', s))['high']['precision'] == 1


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
