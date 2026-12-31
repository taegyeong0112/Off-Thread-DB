# group.py의 who()를 감싸 잘못 잡는 경우를 거른 판정. "I'm not a lawyer", "as the time it took the professor", 지난 일로 말한 "as a student", 직업인지 취미인지 모를 말 등을 뺀다.
import re,sys
import group as G
HYP=re.compile(r"\bas an? (?:[\w'’-]+ ){0,3}[\w-]+,? (?:you|your|it is your|one|we (?:must|should|need))\b[^.]*",re.I)
QT=re.compile(r'["“][^"“”]{0,400}["”]')
NOGAP=re.compile(r"\b(?:not|never|no|n't|it|took|what|time|that|this|is|was|are|be|of|about|to|talking|like|for|if|who|which|from|with|than|by|when|asked|told|your|his|her|their|our|good|better|between|and the|or)\b|n['’]t\b",re.I)
WEAK={'programmer','photographer','musician','artist','writer','author','scientist','researcher','coach','illustrator','software developer','scientist'}
SPOUSE=re.compile(r'\b(?:wife|husband)\b',re.I)
OKST=re.compile(r"^(?:,? (?:myself|currently|right now)\b|[^.!?]{0,50}?,? (?:I|i) (?:am|'m|’m|have|think|would|feel|find|expect|want|can|do|don't|don’t|prefer|agree|believe|support|oppose|know|see|understand|need|hope|urge|strongly|personally)\b)")
MORE=re.compile(r"\bmy (?:own )?(?:\w+[- ]){0,3}?(?:child|kid|son|daughter|kids|children|teenager|grandson|granddaughter|grandchildren|grandkids|stepson|stepdaughter)\b(?!hood)|\bI have (?:a|an|two|three|four|five|\d) (?:\w+[- ]){0,4}?(?:child|children|kids?|sons?|daughters?|teenagers?)\b",re.I)
MYNO=re.compile(r"\bmy (?:friend|neighbo|sister|brother|parent|mother|father|mom|dad|cousin|boss|teacher|partner|girlfriend|boyfriend|future|inner|hypothetical|imaginary|host)",re.I)
def who2(t,academic=False):
    raw=t[:8000];t=HYP.sub(' ',QT.sub(' ',raw));t=re.sub(r"\bif (?:i am|i'm|i’m|i were)\b",'if x',t,flags=re.I)
    s=n=None
    for m in G.STU.finditer(t):
        pre=t[max(0,m.start()-25):m.start()]
        if G.FORM.search(m[0]) or G.FORM.search(pre) or re.search(r"\b(?:not|never)\b",m[0]):continue
        if re.match(r'as\b',m[0],re.I):
            if not (re.search(r'\bcurrent',m[0],re.I) or OKST.match(t[m.end():m.end()+70])):continue
            if re.search(r"\b(?:experience|back|time|days|years|worked|did|had|was|were|son|daughter|sister|brother)\b[^.]{0,20}$",pre,re.I):continue
        s=m;break
    for m in G.NON.finditer(t):
        x=m[0]
        if re.match(r'my\b',x,re.I):
            if academic and SPOUSE.search(x):continue
            n=(x,'중간','배우자가 있는 사람' if SPOUSE.search(x) else '자녀·손주가 있는 사람');break
        j=G.JOBW.search(x);r=j[0].lower() if j else ''
        if r in WEAK or r in('wife','husband') and academic:continue
        body=re.sub(r"^(?:as both an?|speaking as an?|as (?:an?|the)|(?:i am|i'm|i’m|im)(?: also| currently| just| only| simply| both)?(?: an?| the)?)",'',x,flags=re.I)
        if NOGAP.search(body):continue
        if re.match(r'as the\b',x,re.I) and not re.match(r"[^.]{0,40}\bI\b",t[m.end():m.end()+45]):continue
        if G.FORM.search(t[max(0,m.start()-12):m.start()]):continue
        if not r:r='가르치는 사람' if re.search('teach|taught',x,re.I) else '성인'
        n=(x,'중간' if academic and r in('가르치는 사람','instructor','teacher') else '높음',r);break
    if not n:
        for m in MORE.finditer(t):
            if MYNO.match(m[0]):continue
            n=(m[0],'중간','자녀·손주가 있는 사람');break
    if s and n:return '미상','학생이라는 말과 다른 신분이 함께 나옴',None,None
    if s:
        w=s[0]+' '+t[s.end():s.end()+45];lv='중·고등학생' if G.K12.search(w) else '대학(원)생' if G.UNI.search(w) else '학생 (학교급 모름)'
        return '학생','글에서 스스로 학생이라고 밝힘: “'+s[0][:70]+'”','높음' if lv!='학생 (학교급 모름)' else '중간',lv
    if n:return '비학생','글에서 스스로 밝힘: “'+n[0][:70]+'”',n[1],n[2]
    return '미상','신분을 밝히지 않음',None,None
