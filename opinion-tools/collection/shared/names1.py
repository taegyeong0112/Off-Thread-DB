# 이름 지우기(추가): 미국 인구조사 이름 목록에 있고, 자료 안에서 소문자로는 거의 안 쓰이는 대문자 단어를 [name]으로
import re,glob,collections
P=glob.glob('/tmp/w/nm/names*/names/')[0]
def rd(f,cut):return {l.split()[0].capitalize() for l in open(P+f) if float(l.split()[2])<cut}
F=rd('dist.male.first',101)|rd('dist.female.first',101);L=rd('dist.all.last',60)
AMB=set('Will May Grace Mark Hope Grant April June Art Chase Virginia Carolina Georgia Dakota Savannah Charlotte Lee Long Young White Brown Black Green Day Joy Faith Christian Jesus Chance Ty Rich Drew Bill Pat Sue Rose Summer Autumn Dawn Guy Merry My Van Mi An In See So Major King Hall Penn Jefferson Lincoln Washington Madison Henry Harry Potter Shakespeare Martin Luther Austin Houston Jackson Clay Wade Tyler Augusta Florence Paris China India Asia Israel Jordan America Holly Ivy Olive Pearl Ruby Amber Crystal Iris Star Destiny Angel Baby Google Zoom Lane Page Marshall Vernon Stafford Franklin Warren Clifton Arlington Loudoun Fairfax Orange Prince William Edward George Louisa Mercedes Alexandria Norfolk Chesterfield Alma Man Boy Many Else Son Echo Season Delta Royal Real Frank Earnest Ok Kam Le Do Ha Un To No Hong Kong Man Kit Kindle Trinity Millennium August Florida Santa Savanna Easter Ed Dean Carol Magnolia Ann Asia Kindergarten Maria Cruz Diego Francisco Antonio Jose Barbara Clair Ashland Princess Marine Junior Alexa Siri Francis Page Bruno Mercy Ben January February March May July September October November December Sunday Monday Tuesday Wednesday Thursday Friday Saturday Na Tu Sau Park Buena San Maryland German Forest Emerita Los Las De La El Da Di My Al Christ'.split())
def scrub(texts):
    c=collections.Counter(w for t in texts for w in re.findall(r'\b[a-z]{2,}\b',t))
    N={n for n in F if n not in AMB and c[n.lower()]<1}
    L2={n for n in L if n not in AMB and c[n.lower()]<1}
    pat=re.compile(r'\b([A-Z][a-z]+)((?: [A-Z]\.?)? [A-Z][a-z]+(?:-[A-Z][a-z]+)?)?\b')
    hit=collections.Counter()
    def r(m):
        a,b=m[1],m[2]
        if a in N or (a in F and a not in AMB and b and b.split()[-1] in L2):
            if b and (b.split()[-1] in L or b.split()[-1].capitalize() in F) :hit[m[0]]+=1;return '[name]'
            hit[a]+=1;return '[name]'+(b or '')
        return m[0]
    T=re.compile(r"\b(Mr|Mrs|Ms|Miss|Dr|Delegate|Del|Senator|Sen|Principal|Coach)(\.?) (?!Speaker|Chair|President)([A-Z][\w'’-]+)")
    out=[]
    for t in texts:
        t=T.sub(lambda m:(hit.update([m[0]]),f'{m[1]}{m[2]} [name]')[1],t);t=pat.sub(r,t);t=re.sub(r"\[name\] ([A-Z][a-zA-Z'’-]{2,})",lambda m:'[name]' if c[m[1].lower()]<1 and m[1] not in AMB else m[0],t);out.append(t)
    return out,hit
