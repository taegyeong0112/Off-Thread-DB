# 안건을 뽑고, 안건마다 찬성 글과 반대 글을 100개씩 모으기

AI를 가장 적게 쓰도록 만든 흐름이다. 네 축 점수는 여기서 매기지 않는다. 모은 글은 찬반 비율을 셀 때 쓰지 않는다.

| 단계 | 코드 | 하는 일 | AI |
|---|---|---|---|
| 1. 안건 뽑기 | `issue_list.py` | 토론 사이트 제목에서 should를 묻는 것만 모아 묶고, 커뮤니티 글이 300개 이상인 안건만 남긴다 | 0번 |
| 2. 찬반 거르기 | `stance_rules.py`와 `stance_rules/안건.json` | 단어 조합으로 찬성 글과 반대 글을 고른다. 코드는 하나이고 안건마다 규칙 파일만 더한다 | 규칙을 쓸 때 1번, 고칠 때마다 1번 |
| 3. 100개씩 뽑기 | `pick_sides.py pick` | 겹치는 글과 같은 사람의 글을 빼고 커뮤니티를 섞어 고른다. 모자라면 토론 사이트 글로 채우고, 그래도 모자라면 600~1,200자인 긴 토론 글까지 쓴다 | 0번 |
| 4. 확인 | `pick_sides.py sheet`, `check` | 쪽마다 일부를 어느 쪽인지 가리고 읽어서, 50%를 넘게 맞으면 쓴다 | 새 안건은 쪽마다 5~7개 |

```sh
python3 issue_list.py DB_폴더 안건목록.tsv
python3 pick_sides.py pick DB_폴더 결과_폴더 --issues drugs,guns,religion
python3 pick_sides.py sheet 결과_폴더 drugs 시험지.txt        # ?를 1(찬성), -1(반대), 0(그 밖)으로 바꿔 적는다
python3 pick_sides.py check 결과_폴더 drugs 시험지.txt
```

결과에는 원문이 들어 있으므로 공개 레포에 올리지 않는다.

## 규칙 파일

```json
{"issue": "drugs", "topic": "대마초를 합법화해야 하는가? (미국)",
 "high": ["should|must|need to + legalize + weed|marijuana"],
 "low": ["weed|marijuana + should be illegal|should stay illegal"],
 "drop": ["medical|medicinal"],
 "titles": {"high": ["marijuana + legal|legalized"], "low": ["marijuana + illegal|banned"], "drop": ["medical"], "about": "marijuana|weed|drug*", "skip": ["not sure"]}}
```

- `high`는 찬성, `low`는 반대, `drop`은 있으면 고르지 않는 말이다. `+`로 나눈 부분이 모두 12단어 안에 있어야 하고, `|`는 이 가운데 하나, `*`는 뒤에 무엇이 붙어도 된다는 뜻이다.
- `>`는 이 순서로 바로 이어진다는 뜻이다(사이에 3단어까지). `ban > hunting`은 "ban all hunting"에는 맞고 "hunting ban"에는 맞지 않는다. 학교, 투표, 우주처럼 흔한 말이 든 안건은 `+`만 쓰면 딴 이야기가 많이 걸리므로 `>`를 쓴다.
- 바로 앞에 부정하는 말이 있으면 맞지 않은 것으로 본다. 찬성과 반대에 모두 걸린 글은 고르지 않는다. `>`로 남의 말을 옮긴 줄에는 규칙을 대지 않는다.
- `titles`는 토론 사이트 제목용이다. 제목이 어느 쪽 주장인지만 정하면, 글쓴이가 그 제목에 찬성했는지 반대했는지가 자료에 적혀 있어서 글의 찬반을 읽지 않고 알 수 있다. `about`은 글에 꼭 있어야 하는 말, `skip`은 있으면 빼는 말이다. `exact`는 제목 전체가 그 말과 같을 때만 맞는다(예: 제목이 "Gay Marriage" 하나뿐인 토론).

여러 안건을 한꺼번에 더할 때는 `make_rules.py`의 `ISSUES` 표에 안건마다 한 줄씩 쓰고 `python3 make_rules.py`를 돌린다. 안건을 부르는 말에 "합법으로 해야", "금지해야" 같은 흔한 틀을 붙여 규칙 파일을 만든다. 그 안건에만 있는 말은 같은 줄에 따로 적는다. 지금 40개를 이렇게 만들었다. 표를 고치면 규칙 파일을 다시 만들어 함께 커밋한다.

새 안건의 규칙은 `stance_rules.draft_prompt()`로 AI에게 한 번 쓰게 하고 `read_draft()`로 검사한다. `titles`는 아직 손으로 더해야 한다.

## 결과 (안건.json)

- `found`: 규칙이나 토론 제목으로 찾은 글 수, `picked`: 뽑은 수, `ai_calls`: 항상 0.
- `points[]`: `text`, `context`(원글 제목), `year`, `community`, `source`, `side`(1 찬성, -1 반대), `by`(`rule` 단어 규칙, `own_side` 글쓴이가 고른 편), `rule`(걸린 규칙).

## 한계

- **100개를 못 채운 쪽이 많다.** 86쪽 중 18쪽만 채웠고 26쪽은 20개도 안 된다. 규칙을 넓히면 수는 늘지만 틀린 글이 더 빨리 는다.
- **규칙만으로는 안건에 따라 많이 틀린다.** 안건 43개의 쪽별 수와 맞은 비율은 [결과](../calibration/fill/README.md)에 있다. 틀린 글은 나중에 네 축을 채점할 때 걸러진다. 그 전에는 [자동 채우기](FILL.md)가 댓글 수로 세지 않고 먼저 읽을 글로만 쓴다. 쪽마다 100개를 뽑아서 50%만 맞아도 찬반 합쳐 100개쯤 남는다.
- 토론 사이트 글은 2007~2018년 것이고 말투가 커뮤니티 댓글과 다르다. 이용 조건은 비상업이다. 커뮤니티 글이 모자랄 때만 쓴다.
- 안건 목록은 토론 사이트에서 물은 것이라 최근 안건(예: AI 규제)은 적게 나온다. 뜻이 안 통하는 제목도 섞여 있어 사람이 골라야 한다.
- 해로운 글은 눈에 띄는 표현만 거른다. 화면에 쓰기 전에 다시 봐야 한다.
