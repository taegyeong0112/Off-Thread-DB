"""표본 120개(relevance.tsv)의 '물음에 맞는 글' 비율로 안건마다 쓸 수 있는 글 수를 어림한다. 실행: python3 estimate.py 작업폴더(count.py의 것)"""
import collections, csv, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HIGH = .5
read = lambda n: list(csv.DictReader(open(os.path.join(HERE, n), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


def main(work):
    S, R = read('relevance.tsv'), read('counts.tsv'); H = np.load(os.path.join(work, 'hits.npy')); J = H[:, 0].astype(int); n = np.bincount(J, minlength=len(R)); top = np.bincount(J, H[:, 2] >= HIGH, len(R))
    assert [int(r['posts']) for r in R] == n.tolist()
    def rate(rows):
        k, m = sum(r['verdict'] == '물음' for r in rows), len(rows); p, z = k / m, 1.96; c = (p + z * z / 2 / m) / (1 + z * z / m); h = z * math.sqrt(p * (1 - p) / m + z * z / 4 / m / m) / (1 + z * z / m); print('  %d/%d = %.0f%% (95%% %.0f~%.0f)' % (k, m, 100 * p, 100 * (c - h), 100 * (c + h))); return p
    print('전체, 0.5 미만, 0.5 이상'); rate(S); lo = rate([r for r in S if float(r['similarity']) < HIGH]); hi = rate([r for r in S if float(r['similarity']) >= HIGH]); e = (n - top) * lo + top * hi
    for name, v in (('찾은 글', n), ('어림한 맞는 글', e)): print(name, {t: int((v >= t).sum()) for t in (10, 30, 50, 100)})
    F = collections.defaultdict(list)
    for r, a, b in zip(R, n, e): F[r['field']].append((a, b))
    for f, v in sorted(F.items(), key=lambda x: -len(x[1])): print('| %s | %d | %d | %d | %d | %d |' % (f, len(v), *(sum(a >= t for a, _ in v) for t in (30, 50, 100)), sum(b >= 30 for _, b in v)))
    for t in (30, 50): print('맞는 글 %d개 이상인 안건에서 안건당 최대 100개씩 읽으면' % t, int(np.minimum(n[e >= t], 100).sum()))
    with open(os.path.join(HERE, 'estimate.tsv'), 'w', encoding='utf-8') as out:
        out.write('id\tfield\tstatement\tposts\tposts_similar\texpected_on_question\n')
        for i in np.argsort(-e, kind='stable'): out.write('%s\t%s\t%s\t%d\t%d\t%.0f\n' % (R[i]['id'], R[i]['field'], R[i]['statement'], n[i], top[i], e[i]))


if __name__ == '__main__': main(sys.argv[1])
