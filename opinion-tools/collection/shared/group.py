# who(글) → (학생/비학생/미상, 근거, 확실한 정도, 신분). 영어 글용. 한국어용은 who_ko(글)
import re
# 글쓴이가 자기 신분을 스스로 밝힌 문장만 근거로 쓴다
A=r"(?:i am|i'm|i’m|im)(?: also| currently| just| only| simply| both)?"
ADJ=r"(?:(?:proud|concerned|current|currently|full[- ]time|part[- ]time|dedicated|passionate|young|simple|lowly|low[- ]income|first[- ]generation|international|foreign|graduating|incoming|rising|fellow|\d+(?:[- ]year[- ]old|st|nd|rd|th)?|year old|years?|freshman|sophomore|junior|senior|first|second|third|fourth|fifth|final|last|disabled|transgender|trans|gay|queer|lesbian|black|white|asian|american|female|male|public|private|state|f-?1|nursing|law|medical|med|dental|pharmacy|graduate|grad|undergraduate|undergrad|master'?s|masters|doctoral|phd|ph\.d\.?|mba|college|university|high|middle|elementary|school|highschool|engineering|computer|science|biology|chemistry|physics|psychology|history|political|business|art|music|education|stem|social|work|public|health|chinese|indian|korean|former|gcse|a[- ]level|sixth[- ]form|secondary|year \d+|secondary school|primary)[, /-]*)"
STU=re.compile(rf"\b(?:{A} an? |as an? ){ADJ}{{0,7}}student\b(?!s| advis\w+| recruit\w+| program| office|'s|’s|[ -](?:loan|borrower|teacher|affairs|advoc|debt|services|athlete'?s|support|success|conduct|financial|aid|activist group|organization|worker at|who (?:graduated|finished)|(?:of|union|council|body|group|organi)))|\b{A} (?:currently )?(?:in|entering|attending) (?:the )?(?:(?:[5-9]|1[0-2])th grade|high ?school|middle school|college right now)\b|\b{A} an? (?:{ADJ}{{0,3}})(?:high ?schooler|middle ?schooler|undergrad|undergraduate|freshman|sophomore|sixth former)\b|\b{A} an? (?:freshman|sophomore|junior|senior) (?:at|in|from) [^.]{{0,40}}(?:school|college|university|high)|\b{A} (?:only )?1[2-8][- ]?(?:years?|yrs?)?[- ]?old\b",re.I)
FORM=re.compile(r"\bformer(?:ly)?\b|\bwhen i was\b|\bif i am\b|\bonce\b|\bused to\b|\bwas a\b|\bex-",re.I)
PAST=re.compile(r"(?:experiences?|time|days|years?|back|began|started|first came|graduated|attended|treated|seen|viewed|classified|enrolled|admitted|qualif\w+|counted) *$|\b(?:he|she|they|him|her|them|son|daughter|harry)\b[^.]*$",re.I)
K12=re.compile(r"\b(?:high ?school|middle ?school|elementary|(?:[5-9]|1[0-2])th grade|high ?schooler|middle ?schooler|\b1[1-8][- ]year)",re.I);UNI=re.compile(r"college|university|undergrad|grad|master|phd|ph\.d|doctoral|law|medical|med |nursing|mba|dental|pharmacy|f-?1|international",re.I)
JOB=r"(?:parent|mother|father|mom|mum|dad|grandmother|grandfather|grandparent|grandma|grandpa|teacher|educator|professor|instructor|lecturer|librarian|principal|superintendent|counsell?or|social worker|taxpayer|tax payer|nurse|physician|doctor|pediatrician|paediatrician|attorney|lawyer|veteran|pastor|retiree|pensioner|employer|farmer|engineer|psychologist|therapist|homeowner|business owner|small business owner|police officer|firefighter|paramedic|accountant|carer|caregiver|coach|scientist|researcher|artist|writer|author|illustrator|musician|photographer|software developer|programmer|dietitian|nutritionist|school nurse|vape shop owner|wife|husband)"
NON=re.compile(rf"\b(?:{A} (?:an? |the )?|as (?:an? |the )|as both an? |speaking as an? )(?:(?!(?:not|never|no|longer|talking|speaking|the|a|an|of|to|that|this|for|from|with|by|about|and|or|but|my|your|our|his|her|their|sure|asking|against|if|is|was|who|told|because|in|on|at|as|it|you|i|we|they)\b)[\w'’.-]+[, /]+){{0,4}}?{JOB}\b(?!'s|’s|s'|[ -]teacher (?:association|conf))|\b{A} (?:retired|an? (?:adult|retired \w+))\b|\b{A} (?:[3-9]\d)[- ]?(?:years?|yrs?)[- ]old|\bmy (?:own )?(?:(?:\w+[- ]){{0,4}}?(?:year[- ]old|yo) |oldest |youngest |older |younger |eldest |two |three |four |adult |teenage |little |disabled |autistic )?(?:child|kids|children|grandchildren|grandkids|son|daughter|grandson|granddaughter|wife|husband)\b|\bi(?: have|'ve|’ve) (?:been teaching|taught)\b|\bi (?:currently )?teach\b",re.I)
JOBW=re.compile(rf"\b{JOB}\b",re.I)
STV=re.compile(r"student teacher|student loan",re.I)
def who(t):
    s=n=None
    for m in STU.finditer(t):
        if FORM.search(m[0]) or PAST.search(t[max(0,m.start()-45):m.start()]) or FORM.search(t[max(0,m.start()-25):m.start()]) or re.search(r'\bif\s*$',t[:m.start()][-6:],re.I):continue
        if re.match(r"as an? \w+ student",m[0],re.I) and re.match(r"[,.]? (?:should|would|can|may|must|has)\b",t[m.end():]):continue
        s=m;break
    for m in NON.finditer(t):
        if re.match(r'as the\b(?!.*\b(?:parent|mother|father|mom|dad)\b)',m[0],re.I):continue
        if re.search(r'\bif\s*$',t[:m.start()][-6:],re.I):continue
        n=m;break
    if s and n:
        # 둘 다 있으면: 자녀·교사라고도 밝힌 경우라 하나로 정하지 않음 (예: 대학원생이면서 교사)
        return '미상','학생이라는 말과 다른 신분이 함께 나옴',None,None
    if s:
        w=s[0]+' '+t[s.end():s.end()+45];lv='중·고등학생' if K12.search(w) else '대학(원)생' if UNI.search(w) else '학생 (학교급 모름)'
        return '학생','글에서 스스로 학생이라고 밝힘: “'+s[0][:70]+'”','높음' if lv!='학생 (학교급 모름)' else '중간',lv
    if n:
        j=JOBW.search(n[0]);r=j[0].lower() if j else '성인'
        fam=re.match(r'my\b',n[0],re.I)
        return '비학생','글에서 스스로 밝힘: “'+n[0][:70]+'”','중간' if fam else '높음','자녀·배우자가 있는 사람' if fam else r
    return '미상','신분을 밝히지 않음',None,None


# 한국어
W_=r"(?:저는|전|제가|나는|저희는|안녕하세요[.,! ]*|안녕하십니까[.,! ]*)";B_=r"[^.!?\n]{0,28}?"
E_=r"(?:입니다|이에요|예요|에요|이며|이고|인데|이라|으로서|으로써|로서|임다|임니다|이자|재학중|재학 중|에 재학)"
ST_=re.compile(rf"{W_}{B_}(초등학생|중학생|고등학생|중고등학생|고등학교 ?[1-3]학년(?: ?학생)?|중학교 ?[1-3]학년(?: ?학생)?|고[1-3](?: ?학생)?|중[1-3](?: ?학생)?|수험생|재수생|대학생|대학원생|여고생|남고생|여중생|남중생|학생) ?{E_}")
NS_=re.compile(rf"{W_}{B_}(학부모|엄마|아빠|부모|어머니|아버지|직장인|회사원|교사|선생님|주부|간호사|의사|약사|공무원|자영업자|소상공인|농부|기사|강사|교수|군인|소방관|경찰관|사회복지사|보육교사|가장|취준생|(?:[3-8]0)대(?: ?[가-힣]{{0,6}})?|(?:[3-8]\d)(?:세|살)[^.]{{0,8}}) ?{E_}")

def who_ko(t):
    h=t[:1500];s=ST_.search(h);n=NS_.search(h)
    if s and re.search(r'의 (엄마|아빠|부모|학부모)|학생의|선생|둔 |키우|아이',s[0]):s=None
    if s and n:return '미상','학생이라는 말과 다른 신분이 함께 나옴',None,None
    if s:return '학생','글에서 스스로 밝힘: “'+s[0][-40:]+'”','중간' if s[1]=='학생' else '높음',s[1]
    if n:return '비학생','글에서 스스로 밝힘: “'+n[0][-40:]+'”','높음',n[1]
    return '미상','신분을 밝히지 않음',None,None
