"""안건 후보마다 커뮤니티 DB에 관련 글이 몇 개 있는지 센다. 글을 읽거나 찬반을 매기지 않는다.
관련 글 = 안건의 단어가 모두 나오고, 안건 문장과의 임베딩 유사도가 기준(기본 0.35) 이상인 글.
실행: python3 count.py DB폴더 작업폴더 모델폴더     posts.tsv와 벡터에는 원문이 있으니 작업폴더는 레포 밖에 둔다. 도중에 멈춰도 이어서 한다.
모델은 all-MiniLM-L6-v2의 int8 판(onnx/model_qint8_avx512_vnni.onnx)을 model.onnx로, tokenizer.json과 함께 둔다."""
import csv, html, json, os, re, sqlite3, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PART, CUT = 20000, .35
DB = ['블루스카이', '해커뉴스_사회이슈', '노스트르', '레미', '레딧', '마지널레볼루션', '마지널레볼루션_2019년까지', '바이오로고스', '카토크', '쿼터투스리', '피스풀사이언스', '스택익스체인지_최근']     # 트루스소셜은 약관 때문에 뺀다
clean = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>|https?://\S+', ' ', t or ''))).strip()


def candidates():
    """새 후보(id가 c로 시작하고 숫자)는 단어 앞 경계를 지키고, 전부터 있던 안건의 식은 그대로 쓴다"""
    out = []
    for r in csv.DictReader(open(os.path.join(HERE, 'candidates.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
        new = re.fullmatch(r'c\d{4}', r['id']); out.append(dict(r, rx=[re.compile(r'(?<!\w)(?:%s)' % p if new else p, re.I) for p in r['patterns'].split(' && ')]))
    return out


def collect(db, path):
    """영어, 50~600자, 봇·링크 공유·되풀이된 글·찬반 표현으로 찾은 글을 뺀 것"""
    seen = set()
    with open(path + '.part', 'w', encoding='utf-8') as out:
        for f in DB:
            c = sqlite3.connect(os.path.join(db, '커뮤니티_%s.db' % f)); made = "and coalesce(m.stance_query, '') = ''" if 'stance_query' in {r[1] for r in c.execute('pragma table_info(post_meta)')} else ''
            for uid, t, thread in c.execute("""select p.uid, p.text, p.context_id from posts p join post_meta m on m.post_id = p.id where p.lang = 'en' and coalesce(m.bot_label, 0) = 0
                  and coalesce(m.link_share, 0) = 0 and coalesce(m.repeat_n, 1) < 3 and length(p.text) between 50 and 1200 """ + made):
                t = clean(t); key = re.sub(r'\W+', '', t.lower())[:80]
                if 50 <= len(t) <= 600 and key not in seen: seen.add(key); out.write('%s\t%s\t%s\t%s\n' % (f, uid, thread, t))
    os.replace(path + '.part', path)


def embedder(folder):
    import onnxruntime as ort, tokenizers as tk
    t = tk.Tokenizer.from_file(os.path.join(folder, 'tokenizer.json'))
    if hasattr(t, 'compile'): t.truncation = tk.Truncation(128); t.padding = tk.Padding(); t = t.compile()
    else: t.enable_truncation(128); t.enable_padding()
    o = ort.SessionOptions(); o.intra_op_num_threads = 1; net = ort.InferenceSession(os.path.join(folder, 'model.onnx'), o); names = {i.name for i in net.get_inputs()}

    def run(texts):
        order = sorted(range(len(texts)), key=lambda i: len(texts[i])); out = np.zeros((len(texts), 384), np.float32)
        for a in range(0, len(order), 64):
            b = order[a:a + 64]; e = t.encode_batch([texts[i] for i in b]); m = np.array([x.attention_mask for x in e]); f = dict(input_ids=np.array([x.ids for x in e]), attention_mask=m, token_type_ids=np.zeros_like(m))
            h = net.run(None, {k: v for k, v in f.items() if k in names})[0]; v = (h * m[..., None]).sum(1) / m.sum(1)[:, None]; out[b] = v / np.linalg.norm(v, axis=1)[:, None]
        return out
    return run


def part(job):
    i, rows, work, model, axis = job; path = os.path.join(work, '%03d.npy' % i)
    if not os.path.exists(path): np.save(path + '.tmp.npy', embedder(model)([r[3] for r in rows]).astype(np.float16)); os.replace(path + '.tmp.npy', path)
    S = np.load(path).astype(np.float32) @ axis.T; out = []
    for j, c in enumerate(CAND):
        out += [(j, i * PART + int(k), float(S[k, j])) for k in np.where(S[:, j] >= CUT)[0] if all(x.search(rows[k][3]) for x in c['rx'])]
    return out


def main(db, work, model):
    os.makedirs(work, exist_ok=True); path = os.path.join(work, 'posts.tsv')
    if not os.path.exists(path): collect(db, path)
    rows = [l.rstrip('\n').split('\t', 3) for l in open(path, encoding='utf-8')]; axis = embedder(model)([c['statement'] for c in CAND]); hits = []
    with Pool() as p:
        for h in p.imap(part, ((i // PART, rows[i:i + PART], work, model, axis) for i in range(0, len(rows), PART))): hits += h
    np.save(os.path.join(work, 'hits.npy'), np.array(hits)); n = [{f: 0 for f in DB} for _ in CAND]
    for j, k, _ in hits: n[j][rows[k][0]] += 1
    with open(os.path.join(HERE, 'counts.tsv'), 'w', encoding='utf-8') as out:
        out.write('\t'.join(['id', 'field', 'statement', 'posts', *DB]) + '\n')
        for c, v in zip(CAND, n): out.write('\t'.join(map(str, [c['id'], c['field'], c['statement'], sum(v.values()), *v.values()])) + '\n')


CAND = candidates()
if __name__ == '__main__': main(*sys.argv[1:])
