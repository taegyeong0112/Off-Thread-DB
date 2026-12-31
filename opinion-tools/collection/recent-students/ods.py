# 최소 ODS 읽기
import zipfile,xml.etree.ElementTree as E
def read(p):
    r=E.fromstring(zipfile.ZipFile(p).read('content.xml'));T='{urn:oasis:names:tc:opendocument:xmlns:table:1.0}';X='{urn:oasis:names:tc:opendocument:xmlns:text:1.0}'
    out={}
    for t in r.iter(T+'table'):
        rows=[]
        for w in t.iter(T+'table-row'):
            c=[]
            for x in w:
                if x.tag not in(T+'table-cell',T+'covered-table-cell'):continue
                n=int(x.get(T+'number-columns-repeated',1));v='\n'.join(''.join(q.itertext()) for q in x.iter(X+'p'));c+=[v]*(n if n<200 else 1)
            if any(c):rows.append(c)
        out[t.get(T+'name')]=rows
    return out
