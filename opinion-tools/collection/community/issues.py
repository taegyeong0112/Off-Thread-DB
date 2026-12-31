# 사회 이슈 목록. 이슈마다 (번호, 한국어 이름, 갈리는 질문, 판별 단어, 블루스카이 검색어)
# 기준: 정책·제도·공적 논쟁이라 의견이 갈리는 주제만 넣는다. 개인의 병, 관계, 진로 같은 사적인 주제는 넣지 않는다.
import re
K=r"(?:kids?|child(?:ren)?|teen\w*|minors?|under[- ]?1\d\w?|youth|students?)";S=r"(?:schools?|classrooms?|students?|teachers?|universit\w+|colleges?|homework|essays?)";AI=r"(?:\bai\b|chat ?gpt|artificial intelligence|\bllms?\b)"
L=[
('abortion','임신중지','임신중지를 합법으로 두어야 하나',r"\babortions?\b|\bpro-?life\b|\bpro-?choice\b|\broe v\.? wade\b",['abortion','"pro-life"']),
('guns','총기 규제','총기를 더 규제해야 하나',r"\bgun (?:control|laws?|rights|reform|violence|safety|ownership)\b|\bsecond amendment\b|\b2nd amendment\b|\bassault weapons?\b",['"gun control"','"gun laws"','"second amendment"']),
('immigration','이민·추방','이민과 추방을 더 엄하게 해야 하나',r"\bimmigration\b|\bdeport\w*\b|\b(?:illegal|undocumented) (?:immigrants?|aliens?|migrants?)\b|\basylum seekers?\b|\bborder (?:wall|security)\b",['immigration policy','deportations','"undocumented immigrants"']),
('climate','기후 정책','기후 정책을 더 강하게 해야 하나',r"\bclimate (?:change|crisis|policy|action|denial)\b|\bcarbon tax\b|\bfossil fuel (?:subsid\w+|phase)\w*|\bnet[- ]zero\b",['"climate policy"','"climate change"','"carbon tax"']),
('nuclear','원자력 발전','원자력 발전을 늘려야 하나',r"\bnuclear (?:power|energy|plants?|reactors?)\b",['"nuclear power"','"nuclear energy"']),
('death_penalty','사형제','사형제를 유지해야 하나',r"\bdeath penalty\b|\bcapital punishment\b",['"death penalty"','"capital punishment"']),
('healthcare','의료보험 제도','정부가 의료보험을 책임져야 하나',r"\bmedicare for all\b|\buniversal health ?care\b|\bsingle[- ]payer\b|\bmedicaid (?:cuts?|expansion)\b|\bobamacare\b|\baffordable care act\b",['"universal healthcare"','"medicare for all"','"medicaid cuts"']),
('trans_rights','트랜스젠더 권리','트랜스젠더 관련 규제가 옳은가',r"\btrans(?:gender)? (?:rights|athletes?|women in sports?|ban)\b|\bbathroom (?:bill|ban)\b|\bgender[- ]affirming care\b.{0,60}\b(?:ban|law|bill|court|policy)\w*",['"trans rights"','"trans athletes"','"bathroom bill"']),
('same_sex_marriage','동성 결혼','동성 결혼을 인정해야 하나',r"\b(?:same[- ]sex|gay) marriage\b|\bmarriage equality\b|\bobergefell\b",['"same-sex marriage"','"gay marriage"','"marriage equality"']),
('drugs','대마초·마약 정책','대마초를 합법화해야 하나',r"\b(?:legali[sz]\w+|decriminali[sz]\w+)\b.{0,40}\b(?:marijuana|cannabis|weed|drugs?)\b|\b(?:marijuana|cannabis|weed|drug) (?:legali[sz]ation|decriminali[sz]ation|laws?|policy)\b|\bwar on drugs\b",['"marijuana legalization"','legalize weed','"war on drugs"','"cannabis legalization"']),
('min_wage','최저임금','최저임금을 올려야 하나',r"\bminimum wage\b|\bliving wage\b",['"minimum wage"','"living wage"']),
('wealth_tax','부자 증세','부자에게 세금을 더 걷어야 하나',r"\bwealth tax\b|\btax(?:ing)? the (?:rich|wealthy|billionaires)\b|\bbillionaires? tax\b|\btax cuts? for the (?:rich|wealthy)\b",['"wealth tax"','"tax the rich"','"taxing billionaires"']),
('ubi','기본소득','기본소득을 도입해야 하나',r"\buniversal basic income\b|\bbasic income\b|\bUBI\b",['"universal basic income"','"basic income"']),
('unions','노동조합·파업','노동조합의 힘을 키워야 하나',r"\blabor unions?\b|\bunioni[sz]\w+\b|\bright[- ]to[- ]work\b|\bunion[- ]busting\b",['"labor unions"','unionize','"union busting"']),
('housing','주거·임대료','임대료를 규제하고 집을 더 지어야 하나',r"\brent control\b|\bhousing (?:crisis|affordability|policy|shortage)\b|\bzoning (?:laws?|reform)\b|\bnimby\w*\b|\byimby\w*\b",['"rent control"','"housing crisis"','nimby']),
('tariffs','관세','관세를 올려야 하나',r"\btariffs?\b",['tariffs']),
('student_debt','학자금·등록금','학자금 빚을 없애 주어야 하나',r"\bstudent (?:loan|debt)s?\b|\bfree college\b|\bcollege tuition\b|\btuition[- ]free\b",['"student loans"','"student debt"','"free college"']),
('dei','다양성 정책·대입 우대','소수자 우대 정책이 필요한가',r"\baffirmative action\b|\blegacy admissions?\b|\b(?:DEI|diversity,? equity,? and inclusion)\b",['"affirmative action"','"DEI" policy','"legacy admissions"']),
('school_phones','학교 휴대폰 금지','학교에서 휴대폰을 금지해야 하나',r"\b(?:cell|smart|mobile)?[- ]?phones?\b.{0,60}\b(?:schools?|classrooms?)\b|\b(?:schools?|classrooms?)\b.{0,60}\b(?:cell|smart|mobile)?[- ]?phones?\b(?! number)",['"phone ban" school','"phones in schools"','cellphone ban schools','"cell phones" classroom','phones classroom students','"phone-free schools"','"school phone ban"','"phones in class"','cell phones high school teachers']),
('kids_social','청소년 SNS 규제','청소년의 SNS를 막아야 하나',rf"\bsocial media\b.{{0,60}}\b{K}\b|\b{K}\b.{{0,60}}\bsocial media\b|\bage[- ]verification\b|\bkids online safety act\b|\bkosa\b",['"social media ban" kids','"age verification"','social media teens ban','"kids online safety act"']),
('ai_school','학교에서 AI 쓰기','학생이 AI를 써도 되나',rf"{AI}.{{0,80}}\b{S}\b|\b{S}\b.{{0,80}}{AI}",['chatgpt students','"AI in schools"','AI homework cheating','"AI in the classroom"','AI essays students','chatgpt professor','AI teachers classroom','"AI" students cheating']),
('ai_rules','AI 규제·저작권','AI를 더 규제해야 하나',rf"\bai (?:regulation|safety|copyright|act|companies|art|slop|data centers?)\b|\bregulat\w+ {AI}|\bgenerative ai\b.{{0,60}}\b(?:steal\w*|theft|copyright|ban\w*|ethic\w*|artists?|environment\w*)\b|\bdata centers?\b.{{0,60}}\b(?:water|electric\w*|communit\w+|ban|moratorium)\b",['"AI regulation"','"generative AI" theft','"AI data centers"','"AI copyright"']),
('surveillance','감시·개인정보','감시 기술과 개인정보 수집을 제한해야 하나',r"\b(?:mass|government|police) surveillance\b|\bfacial recognition\b|\bflock cameras?\b|\bdata privacy\b|\bend[- ]to[- ]end encryption\b|\bchat control\b",['"mass surveillance"','"facial recognition"','"data privacy"','"flock cameras"']),
('police','경찰 개혁','경찰을 크게 바꿔야 하나',r"\bpolice (?:brutality|reform|violence|accountability|funding)\b|\bdefund the police\b|\bqualified immunity\b",['"police reform"','"police brutality"','"qualified immunity"']),
('vaccines','백신 의무화','백신을 의무로 해야 하나',r"\bvaccin\w+ (?:mandates?|requirements?|exemptions?|policy)\b|\banti-?vax\w*\b|\bmandatory vaccin\w+\b",['"vaccine mandates"','"vaccine requirements"','antivax']),
('voting','선거 제도','선거 제도를 바꿔야 하나',r"\bvoter (?:id|suppression|fraud)\b|\belectoral college\b|\bgerrymander\w*\b|\branked[- ]choice\b|\bmail[- ]in (?:ballots?|voting)\b",['"voter ID"','"electoral college"','gerrymandering','"ranked choice voting"']),
('gaza','이스라엘·팔레스타인','이스라엘 지원을 이어가야 하나',r"\bgaza\b|\bpalestin\w+\b|\bzionis\w+\b|\bnetanyahu\b",['gaza','palestinians']),
('ukraine','우크라이나 지원','우크라이나를 계속 도와야 하나',r"\bukrain\w+\b.{0,80}\b(?:aid|support\w*|fund\w*|weapons?|peace|nato|war)\b|\b(?:aid|support\w*|weapons?|peace|nato)\b.{0,80}\bukrain\w+\b",['ukraine aid','ukraine peace','ukraine nato']),
('self_driving','자율주행차','자율주행차를 도로에 허용해야 하나',r"\bself[- ]driving\b|\bdriver-?less (?:cars?|taxis?|vehicles?)\b|\bautonomous (?:cars?|vehicles?|trucks?|taxis?)\b|\brobo-?taxis?\b|\bwaymos?\b",['waymo','"self-driving cars"','robotaxi','"driverless cars"']),
('cars_transit','자동차·대중교통','차 대신 대중교통에 투자해야 하나',r"\bcongestion pricing\b|\bcar[- ]dependen\w+\b|\bbike lanes?\b|\bpublic (?:transit|transport\w*) (?:fund\w*|cuts?|investment)\b|\bhigh[- ]speed rail\b",['"congestion pricing"','"bike lanes"','"car dependency"','"high speed rail"']),
('books','책 금지·검열','학교 도서관 책을 빼도 되나',r"\bbook bans?\b|\bbann(?:ed|ing) books\b|\bbooks? banning\b",['"book bans"','"banned books"','"banning books"']),
('school_choice','공교육·바우처','사립학교 바우처를 주어야 하나',r"\bschool (?:choice|vouchers?)\b|\bvouchers?\b.{0,40}\bschools?\b|\bcharter schools?\b|\bdepartment of education\b",['"school vouchers"','"school choice"','"charter schools"','"department of education"']),
('free_speech','표현의 자유','혐오 표현도 막지 말아야 하나',r"\bfree(?:dom of)? speech\b|\bhate speech\b|\bfirst amendment\b|\bcancel culture\b",['"free speech"','"hate speech"','"cancel culture"']),
('religion','종교와 정치','종교가 법과 학교에 들어와도 되나',r"\bseparation of church and state\b|\bchristian nationalis\w+\b|\bten commandments\b.{0,60}\b(?:schools?|classrooms?|law)\b|\bprayer in schools?\b|\breligious (?:freedom|liberty)\b",['"separation of church and state"','"christian nationalism"','"religious freedom"']),
('assisted_dying','조력 사망','조력 사망을 허용해야 하나',r"\bassisted (?:dying|death)\b|\beuthanasia\b|\bphysician[- ]assisted\b|\bright to die\b",['"assisted dying"','euthanasia law','"assisted dying" bill']),
('meat','동물권·육식','공장식 축산을 줄여야 하나',r"\bfactory farm\w*\b|\banimal (?:rights|welfare|cruelty laws?)\b|\bmeat (?:tax|consumption|industry)\b|\blab[- ]grown meat\b",['"factory farming"','"animal rights"','"lab-grown meat"']),
('gambling','도박·스포츠 베팅','스포츠 도박을 규제해야 하나',r"\bsports (?:betting|gambling)\b|\bgambling (?:ads?|regulation|industry|laws?)\b|\bprediction markets?\b",['"sports betting"','"sports gambling"','"prediction markets"']),
('remote_work','재택근무','재택근무를 권리로 인정해야 하나',r"\b(?:remote work|return[- ]to[- ]office|work(?:ing)? from home|four[- ]day (?:work ?)?week|4[- ]day (?:work ?)?week)\b",['"remote work"','"return to office"','"four day work week"']),
]
KO={a:b for a,b,*_ in L};Q={a:c for a,b,c,*_ in L};RX={a:re.compile(d,re.I) for a,b,c,d,e in L};QS={a:e for a,b,c,d,e in L}
RX['dei']=re.compile(r"\b(?:[Aa]ffirmative action|[Ll]egacy admissions?|DEI|[Dd]iversity,? [Ee]quity,? (?:and|&) [Ii]nclusion)\b")
# 자기 몸·병·가족 이야기는 이슈 단어가 있어도 뺀다
PRIV=re.compile(r"\b(?:i had an abortion|my (?:own )?abortion|had a miscarriage|my miscarriage|my (?:transition|dysphoria|hysterectomy|suicide|overdose|rape|assault)|i was (?:raped|molested|sexually assaulted)|i (?:have|was diagnosed with) (?:cancer|hiv|depression|bipolar))\b",re.I)
def tag(t):return [k for k,r in RX.items() if r.search(t)]
