# 커뮤니티 구성 보정 시험 (2026-12-31)
- 자료: debate.org 회원 소개 raw.zip (https://zenodo.org/records/13887286, 원자료 CC BY-NC-SA 3.0). 회원 자료는 여기 저장하지 않고 합계만 둔다.
- 실행: `pip install numpy scipy` → `python3 -I experiment.py raw.zip r.json` → 같은 폴더에서 `python3 -I loo.py`
- result.json: 주제별 여론조사 값과 방법별 추정, 평균 오차, 가상 커뮤니티 시험, 활동량 시험
- 회원이 직접 고른 찬반으로 시험했다. 글을 AI가 읽고 채점할 때 생기는 오차는 들어 있지 않다.
- 여론조사 문항은 debate.org의 짧은 쟁점 이름과 뜻이 똑같지 않다.
- loo.py는 같은 폴더의 `r.json`을 읽고 고친다. lean.py는 `python3 -I lean.py result.json`.
