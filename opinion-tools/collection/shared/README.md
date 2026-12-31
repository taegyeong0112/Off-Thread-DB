# 출처별 의견 DB 공통 규칙

출처 하나 = SQLite 파일 하나. 공개할 수 있는 완성본은 `opinion-db/sources/`에 둔다.

## 쓰는 법
```python
import os,sys; os.environ['DB_OUT']='/tmp/out/'; sys.path.insert(0,'opinion-tools/collection/shared')
from common import *; from group import who, who_ko
d=DB('파일이름',('source_id','출처 이름(연도)','원본 주소','이용 조건','상업 이용 가능 여부','받은 날짜','학생/비학생 구분 근거','참고'),번호)
c=d.ctx('question','질문이나 제목','배경 설명','분류',2024)
g=who(글)
i=d.post(context_id=c,kind='comment',grp=g[0],grp_basis=g[1],grp_confidence=g[2],who=g[3],author_no=번호*10_000_000+1,year=2024,text=clean(글,True))
d.link(i,'replies_to',다른_글_id,None,'근거'); d.close()
```

## 규칙
- **번호**: id, context_id, author_no가 겹치지 않도록 출처마다 번호를 하나 쓰고, 번호 × 10,000,000부터 매긴다. 1~19는 '주제별 학생·비학생 점 뽑기', 20~39는 '2018년 이후 학생 글 모으기', 40~59는 '부족한 주제의 비학생 글 모으기'.
- **uid**: 다시 만들어도 바뀌지 않는 글 번호. `post()`가 자동으로 매긴다.
- **position**: 같은 맥락 안의 원래 순서(오래된 것부터). 원본 순서를 알면 직접 넣는다.
- **grp**: 확인되지 않으면 추측하지 말고 '미상'. grp_basis에 근거를 적는다.
- **own_stance**: 글쓴이 본인이 고른 찬반만. 비어 있으면(null) 알 수 없음이고, neutral은 본인이 중립을 고른 것. 다른 사람이나 AI가 매긴 값은 stance_labels에 made_by와 함께 넣는다.
- **개인정보**: 이름, 회원 이름, 프로필 주소, 원래 글 주소를 넣지 않는다. `clean(글, True)`가 이메일, 전화, 링크, 흔한 자기소개 이름을 지우지만 완전하지 않다.
- 같은 양식을 복사한 글은 하나만 남기고 same_text_count에 횟수를 적는다.
- `BAD`에 걸리는 글(성적·자해·비하 표현)은 뺀다.
- propositions, axes, axis_scores는 비워 둔다.
- robots.txt와 약관이 자동 수집을 막는 곳은 쓰지 않는다. 파일 하나는 320MB 이하(공유 폴더가 550MB 파일을 거부했음).
