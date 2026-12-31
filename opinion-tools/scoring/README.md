# 축을 받아 '인터넷 전반' 점 만들기

축은 정하지 않는다. 받은 축으로 DB의 실제 글을 채점해 점 데이터를 돌려준다. 화면과 빨간 상자 계산은 들어 있지 않다.

## 입력 (예: spec_phone.json)
```json
{"version":"axis-points-1","topic":"학교 휴대폰 금지","post":"게시물 내용 (없어도 됨)",
 "search":[["phone","휴대폰"],["school","학교"],["ban","금지"]],
 "axes":[{"id":"stance","name":"입장","low":"반대","high":"찬성"}],
 "options":{"candidates":400,"max_source_share":0.35,"genres":["인터넷"],"seed":1}}
```
- low는 -1, high는 +1의 뜻. 축 개수와 내용은 자유.
- search: 묶음마다 하나 이상 들어간 글을 찾는다. 첫 묶음은 본문에 있어야 한다. run()은 search가 없으면 AI에게 만들게 한다.
- search_more(선택): 검색 묶음을 여러 벌 더 줄 수 있다. search에 맞은 글로 먼저 채우고, 모자란 자리를 여기 맞은 글로 채운다.
- read_chars(선택, 기본 900): AI에게 글마다 보여주는 글자 수.
- genres: 인터넷(기본), 과제 글, 청원·공공 의견, 설문·연구. 과제 글은 말투가 훨씬 온건해서 섞으면 공격성 축이 밀린다(학교 휴대폰 글 평균: 과제 글 -0.69, debate.org -0.21, 해커뉴스 -0.16).

## 쓰는 법
```python
from opinion_points import run
data = run(spec, ask, 'DB 폴더', scored_by='모델 이름')   # ask(프롬프트) -> AI 답 문자열
```
한 줄로 끝까지 돌릴 때 (찾기 → 6장씩 동시에 채점 → 검사 → 빠진 글만 다시 → 합치기):
```
python3 opinion_points.py run spec.json points.json --db DB폴더 --cache 채점기록.db
```
- 기본 AI는 로그인된 Claude Code(`claude -p`, sonnet). 다른 AI는 `--ask '명령'`(프롬프트를 표준 입력으로 받고 답을 출력하는 명령)과 `--by '모델 이름'`으로 바꾼다. AI를 바꾸면 `--by`도 꼭 바꿔야 채점 기록이 섞이지 않는다.
- `--cache`를 주면 같은 AI, 주제, 축으로 채점한 글은 다시 묻지 않는다. 중간에 멈춰도 채점한 만큼 남는다.
- 결과의 usage에 요청 수, 글자 수, 걸린 시간이 적힌다. 토큰 수는 AI가 알려줄 때만 적힌다.
- 확인한 것: 저장된 답을 돌려주는 가짜 AI로 전체 흐름. 진짜 AI를 연결한 자동 실행은 아직 안 해 봤다.
- 사용량 어림: 글 200개에 입력 약 5만~6만, 출력 약 7천 토큰(생각하는 토큰은 뺀 값).

AI를 손으로 부를 때: `find spec.json c.json --db 폴더` → `prompts c.json p/` → 답을 `p/0000.answer.json`처럼 저장 → `merge c.json p/ points.json`

댓글도 score_prompts()와 read_answer()로 채점해야 회색 점과 같은 기준이 된다.

## 결과
- points[]: id(문자열), text, context(글이 달린 제목), group(학생/비학생/미상), group_confidence, genre, year, lang, source{name,url,license}, scores{축 id: -1~+1 또는 null}
- null은 "글만 보고 알 수 없음". 0(가운데)과 다르다. 화면에서 그 축을 쓸 때는 빼고, 뺀 개수를 보여준다.
- counts: matched(단어가 맞은 글), judged(읽은 글), failed(AI 답이 잘못돼 뺀 글), off_topic, points, null_by_axis
- 분포는 DB에 있는 글의 분포다. 여론의 비율이 아니다.

## 집단별 통계와 빠진 의견 (point_stats.py)
```
python3 point_stats.py groups points.json --by group -o stats.json
python3 point_stats.py missing points.json comments.json -o missing.json
```
- groups: 집단마다 글 수, 양쪽 비율과 95% 범위, 다섯 단계 분포. `--by school`처럼 점에 있는 아무 열쇠로 나눌 수 있다. 20개보다 적은 집단은 '자료 부족'(enough=false)으로 두고 비율을 내지 않는다.
- differences: 그냥 비교한 차이와, 같은 출처 안에서만 비교한 차이. 출처마다 쓰는 사람과 말투가 달라서 집단 차이는 clear(같은 출처 안에서도 뚜렷함)일 때만 말한다.
- missing: 바깥 글은 많은데 댓글은 드문 구역(빨간 상자) 하나와 대표 글. comments.json은 댓글을 같은 축으로 채점한 같은 형식의 파일이다. 같은 토론의 글은 바깥 글에서 뺀다. clear가 false면 우연일 수 있으니 화면에서 단정하지 말 것.
- 화면에서 고른 구역의 글이 필요하면 `missing(ref, comments, axes, box=[[-1,-.5],[0,.5],[-1,0]])`.
- 사이트마다 분위기가 달라서, 빠진 의견이 '사이트 차이'일 수 있다. 예: 해커뉴스 휴대폰 토론은 모든 출처와 견주면 clear=true(우연일 확률 0.9%)지만 해커뉴스끼리 견주면 false(63%)다. 결과를 보여줄 때 무엇과 견줬는지 함께 적을 것.
- `--only group=학생`이나 `--only source.file=해커뉴스_학교·청소년·AI`로 바깥 글을 좁힌다.

## 파일
- spec_phone.json, spec_phone_4axes.json: 주제 '학교 휴대폰 금지'의 입력 예시
- spec_rights_internet.json, spec_rights_petition.json: 주제 '학생의 인권과 교권 중 무엇을 더 존중해야 하는가?'의 입력 예시
- 시험: `python3 test_opinion_points.py`, `python3 test_point_stats.py`. 시험에 쓰인 글은 모두 지어낸 글이다.
- 채점 결과(points_*.json)와 댓글 예시에는 실제 글이 들어 있어 이 레포에 넣지 않았다.
- opinion_points.py는 `출처별 의견 DB` 원본의 표 구조를 읽는다. DB 폴더는 `--db`로 준다.
