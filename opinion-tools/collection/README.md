# 글 모으기

출처 하나를 SQLite 파일 하나로 만든다. 공통 규칙은 [shared](shared/README.md)에 있다.

- `shared/`: 표 구조, 이름·연락처 지우기, 스스로 밝힌 신분 찾기, 점검
- `community/`: 블루스카이, 레미, 스택익스체인지, 해커뉴스의 사회 이슈 글. `bash update.sh 7`이 지난 7일 글을 더한다
- `universities/`: 미국 정부 공개 의견에서 소속 대학을 밝힌 글
- `api/`: 해커뉴스, 스택익스체인지, 미국 정부 의견, 한국 공개청원
- `recent-students/`: 2018년 이후 공개된 학생 글 자료
- `non-students/`: 학부모, 교사 등 비학생 글
- `first-batch/`: debate.org, 영국 청원, 하와이 의회, 학생 글 등 처음 모은 출처

## 알아 둘 것
- 한 번 쓰고 결과를 남긴 작업 기록에 가깝다. `/tmp/...` 같은 경로가 코드에 적혀 있고, 원자료는 따로 받아야 한다.
- `community/update.sh`는 전에 모은 `raw/`와 `hnold/`가 있는 폴더를 기준으로 만들었다.
- `universities/school.py`는 같은 폴더의 `ipeds.csv`(미국 대학 목록)를 읽는다. 이 레포에는 없다. 필요한 열: unitid, institution_name, alias, state, control, level, size, status.
- `non-students/names1.py`는 미국 인구조사 이름 목록을 읽는다.
- `non-students/ar.py`에서 본문에 남은 이름은 `EXTRA_NAMES` 환경 변수로 넣어 지운다.
- 모은 원문은 공개 레포에 올리지 않는다. 출처마다 이용 조건이 다르다. 블루스카이는 지워진 글을 우리 쪽에서도 지워야 한다(`prune.py`).
