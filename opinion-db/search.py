"""Search every opinion source at once (Python standard library only).

    python opinion-db/search.py '"cell phone" OR "cell phones"'
    python opinion-db/search.py homework --group student --source persuade2 --limit 5

The first run builds a local index in opinion-db/local/, which Git ignores.
Delete that folder after changing a source file.
"""
import argparse, glob, os, sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, 'local', 'index.db')
GROUPS = {'student': '학생', 'non-student': '비학생'}


def build():
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    partial = INDEX + '.partial'
    if os.path.exists(partial):
        os.remove(partial)
    db = sqlite3.connect(partial)
    db.execute("create virtual table posts using fts5(title, text, file unindexed, id unindexed, "
               "grp unindexed, who unindexed, lang unindexed, own_stance unindexed, tokenize='porter')")
    for path in sorted(glob.glob(os.path.join(HERE, 'sources', '*.db'))):
        name = os.path.splitext(os.path.basename(path))[0]
        source = sqlite3.connect(path)
        db.executemany('insert into posts values(?,?,?,?,?,?,?,?)', source.execute(
            'select c.title, p.text, ?, p.id, p.grp, p.who, p.lang, p.own_stance '
            'from posts p left join contexts c using(context_id)', (name,)))
        source.close()
    db.commit()
    db.close()
    os.replace(partial, INDEX)


def search(query, group=None, source=None, limit=10):
    if not os.path.exists(INDEX):
        build()
    sql, values = 'select file, id, grp, who, lang, own_stance, title, text from posts where posts match ?', [query]
    if group:
        sql, values = sql + ' and grp = ?', values + [GROUPS[group]]
    if source:
        sql, values = sql + " and (file = ? or file glob ? || '-[0-9]')", values + [source, source]
    return sqlite3.connect(INDEX).execute(sql + ' order by rank limit ?', values + [limit]).fetchall()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('query', help='SQLite FTS5 query, in the language of the source')
    parser.add_argument('--group', choices=GROUPS)
    parser.add_argument('--source', help='file name in sources/ without .db or the part number')
    parser.add_argument('--limit', type=int, default=10)
    args = parser.parse_args()
    for file, id_, grp, who, lang, stance, title, text in search(args.query, args.group, args.source, args.limit):
        print(f'[{file} {id_}] {grp} / {who} / {lang} / own stance: {stance or "not given"}\n  {title}\n  {text[:200]}\n')
