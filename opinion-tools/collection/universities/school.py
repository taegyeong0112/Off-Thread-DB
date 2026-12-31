# 글쓴이가 스스로 밝힌 소속 대학을 찾는다. find(글) → [(unitid, 역할, 근거 문장, 확실한 정도)]
import csv,re,collections,os
H=os.path.dirname(os.path.abspath(__file__));R=[r for r in csv.DictReader(open(H+'/ipeds.csv')) if r['status']=='Active' and 'year' in r['level'] and not r['level'].startswith('Less')]
INFO={r['unitid']:r for r in R};BY={r['institution_name']:r['unitid'] for r in R}
def norm(s):return ' '.join(w for w in re.sub(r'[^a-z0-9& ]',' ',s.lower().replace("'",'').replace('’','').replace('saint ','st ')).split() if w not in('the','at','in'))
NB={norm(k):v for k,v in BY.items()}
V=collections.defaultdict(set)
def add(n,u):
    n=norm(n)
    if len(n)>3:V[n].add(u)
for r in R:
    n,u=r['institution_name'],r['unitid'];add(n,u);b=re.sub(r'[- ](Main Campus|Main|Global Campus|Twin Cities|Pittsburgh Campus|Seattle Campus|Norman Campus)$','',n);add(b,u)
    for a in re.split(r'[|;]',r['alias']):
        a=a.strip()
        if re.search(r'(univ|colleg|institut)',a,re.I) and len(a.split())>=2:add(a,u)
G=[]  # 캠퍼스를 안 적었을 때 대표 캠퍼스로 보는 이름
FL={'University of Michigan':'University of Michigan-Ann Arbor','University of Minnesota':'University of Minnesota-Twin Cities','University of Illinois':'University of Illinois Urbana-Champaign','University of Texas':'The University of Texas at Austin','University of Maryland':'University of Maryland-College Park','University of Wisconsin':'University of Wisconsin-Madison','University of Colorado':'University of Colorado Boulder','University of North Carolina':'University of North Carolina at Chapel Hill','Indiana University':'Indiana University-Bloomington','University of Washington':'University of Washington-Seattle Campus','University of Pittsburgh':'University of Pittsburgh-Pittsburgh Campus','Ohio State University':'Ohio State University-Main Campus','Penn State':'Pennsylvania State University-Main Campus','Pennsylvania State University':'Pennsylvania State University-Main Campus','Purdue University':'Purdue University-Main Campus','Georgia Tech':'Georgia Institute of Technology-Main Campus','University of Massachusetts':'University of Massachusetts-Amherst','Texas A&M University':'Texas A&M University-College Station','Texas A&M':'Texas A&M University-College Station','Rutgers University':'Rutgers University-New Brunswick','Rutgers':'Rutgers University-New Brunswick','Arizona State University':'Arizona State University Campus Immersion','University of Virginia':'University of Virginia-Main Campus','University of Cincinnati':'University of Cincinnati-Main Campus','University of Tennessee':'The University of Tennessee-Knoxville','University of Nebraska':'University of Nebraska-Lincoln','University of Missouri':'University of Missouri-Columbia','University of Alabama':'The University of Alabama','University of South Carolina':'University of South Carolina-Columbia','University of New Mexico':'University of New Mexico-Main Campus','Oklahoma State University':'Oklahoma State University-Main Campus','University of Oklahoma':'University of Oklahoma-Norman Campus','Louisiana State University':'Louisiana State University and Agricultural & Mechanical College','University of Hawaii':'University of Hawaii at Manoa','Ohio University':'Ohio University-Main Campus','Kent State University':'Kent State University at Kent'}
AL={'UC Berkeley':'University of California-Berkeley','Berkeley':'University of California-Berkeley','UCLA':'University of California-Los Angeles','UC San Diego':'University of California-San Diego','UCSD':'University of California-San Diego','UC Davis':'University of California-Davis','UC Irvine':'University of California-Irvine','UCI':'University of California-Irvine','UCSB':'University of California-Santa Barbara','UC Santa Barbara':'University of California-Santa Barbara','UC Santa Cruz':'University of California-Santa Cruz','UC Riverside':'University of California-Riverside','UIUC':'University of Illinois Urbana-Champaign','MIT':'Massachusetts Institute of Technology','NYU':'New York University','Caltech':'California Institute of Technology','Harvard':'Harvard University','Yale':'Yale University','Yale Law School':'Yale University','Harvard Law School':'Harvard University','Stanford':'Stanford University','Princeton':'Princeton University','Cornell':'Cornell University','Northwestern':'Northwestern University','Georgetown':'Georgetown University','UT Austin':'The University of Texas at Austin','UMass Amherst':'University of Massachusetts-Amherst','Virginia Tech':'Virginia Polytechnic Institute and State University','Columbia University':'Columbia University in the City of New York','Carnegie Mellon':'Carnegie Mellon University','UNC Chapel Hill':'University of North Carolina at Chapel Hill','UPenn':'University of Pennsylvania','USC':'University of Southern California','University of Michigan Law School':'University of Michigan-Ann Arbor','Boston College':'Boston College','ASU':'Arizona State University Campus Immersion','NC State':'North Carolina State University at Raleigh','NC State University':'North Carolina State University at Raleigh','North Carolina State University':'North Carolina State University at Raleigh','Washington University in St. Louis':'Washington University in St Louis','UW Madison':'University of Wisconsin-Madison','UW-Madison':'University of Wisconsin-Madison'}
miss=[]
for k,v in AL.items():
    if norm(v) in NB:V[norm(k)]={NB[norm(v)]}
    else:miss.append(v)
LOW=set()
for k,v in FL.items():
    if norm(v) in NB:V[norm(k)]={NB[norm(v)]};LOW.add(norm(k))
    else:miss.append(v)
SHORT={norm(k) for k in AL if len(k.split())==1}
I=r"(?:\bI am|\bI[’']?m|\bIm|\bAs an?|\bas an?|\bI (?:currently |recently |also |now )?(?:work|serve) as an?|\bI (?:was|have been) an?)"
STU=r"(?:student|undergraduate|undergrad|sophomore|junior|senior|freshman|first[- ]year|candidate|ph\.?d|1L|2L|3L|studying|enrolled|pursuing|scholar)"
FAC=r"(?:professor|faculty|instructor|lecturer|teacher|staff|administrator|director|dean|advis[eo]r|counselor|coordinator|employee|researcher|librarian|postdoc\w*|chair|provost|president|coach|fellow|scientist|chaplain|minister|attorney)"
ALU=r"(?:alum\w*|graduate of|graduate from|graduated|former student|recent graduate|degree)"
G1=r"[^.;!?\n]{0,90}?"
P=[('학생',re.compile(rf"{I}\b{G1}\b{STU}\b{G1}\b(?:at|from|of|with|in|,)\s",re.I)),('학생',re.compile(r"\bI (?:currently |now |presently |also )?(?:attend|study at|go to|go to school at|am attending|am studying at|am enrolled (?:at|in))\s",re.I)),
 ('교직원',re.compile(rf"{I}\b{G1}\b{FAC}\b{G1}\b(?:at|from|of|with|for|in|,)\s",re.I)),('교직원',re.compile(r"\bI (?:currently |now |have )?(?:work|teach|taught|worked) (?:\w+ ){0,3}?(?:at|for)\s",re.I)),
 ('졸업생',re.compile(rf"(?:{I}|\bmy )\b{G1}\b{ALU}\b{G1}\b(?:at|from|of|,)?\s",re.I)),('졸업생',re.compile(r"\bI (?:have )?(?:attended|graduated from|went to|studied at|received my [^.;]{0,50}? (?:from|at)|earned my [^.;]{0,50}? (?:from|at))\s",re.I))]
PASTW=re.compile(r"\b(was|were|former|formerly|when i|used to|graduated|alum\w*|retired|once)\b",re.I);KIN=re.compile(r"\b(son|daughter|child|children|kids|husband|wife|parent|mother|father|mom|dad|grand\w+|high school|incoming|prospective|teach|taught)\b",re.I)
W=re.compile(r"[A-Za-z0-9&’'.-]+")
def uni(t,a,b):  # 앵커 끝에서부터 100자 안에 처음 나오는 대학 이름 (문장을 넘지 않음)
    z=re.split(r'(?<=[a-z)]{2})[.!?;](?:\s|$)|\n',t[a:a+110])[0];T=[(m.start(),m[0]) for m in W.finditer(z)]
    for i,(s,w) in enumerate(T):
        if not w[0].isupper():continue
        for n in range(min(10,len(T)-i),0,-1):
            g=z[s:T[i+n-1][0]+len(T[i+n-1][1])]
            k=norm(g)
            if k in V and k:
                if k in SHORT and n==1 and len(w)<=4 and not w.isupper():continue
                if n>1 and not re.search(r'[A-Z]',T[i+n-1][1]):continue
                if len(V[k])>1:return None,g,a+s+len(g)
                if k in LOW and re.match(r"[ ,-]+(?:at |in )?[A-Z]",z[s+len(g):]) and not re.match(r"[ ,-]+(?:at |in )?(?:I|As|The|In|My|This|Law|School|Medical|College|Department|Graduate)\b",z[s+len(g):]):return None,g,a+s+len(g)
                return next(iter(V[k])),g,a+s+len(g)
    return None
AMB=collections.Counter()
def find(t):
    O={}
    for role,p in P:
        for m in list(p.finditer(t))[:6]:
            u=uni(t,m.end(),0)
            if not u:continue
            span=t[m.start():u[2]]
            if not u[0]:AMB[u[1]]+=1;continue
            if KIN.search(span) and role=='학생':continue
            if re.search(r'\b(son|daughter|child|children|kids|husband|wife|parent|mother|father|high school)\b',span,re.I):continue
            r=role
            if r=='학생' and PASTW.search(span):r='졸업생'
            if r=='학생' and re.search(rf"\b(?:professor|faculty|instructor|lecturer|postdoc\w*|dean|advis[eo]r|director|counselor|coordinator|staff)\b",span,re.I):r='교직원'
            if u[0] not in O:O[u[0]]=(r,span[:220],'중간' if norm(u[1]) in LOW else '높음')
    return [(k,)+v for k,v in O.items()]
if __name__=='__main__':
    import sqlite3,random,sys
    print('못 찾은 이름',miss,'이름',len(V))
    c=sqlite3.connect(H+'/gov.db');n=collections.Counter();ex=[]
    for (t,g) in c.execute("select text,grp from posts where text like '%univ%' or text like '%college%' or text like '%institute%'"):
        for f in find(t):n[f[1],g]+=1;n[INFO[f[0]]['institution_name']]+=1;ex.append(f)
    print(n.most_common(40));print('애매',AMB.most_common(25));random.seed(int(sys.argv[1]))
    for f in random.sample(ex,30):print(f[1],f[3],INFO[f[0]]['institution_name'],'|',f[2])
