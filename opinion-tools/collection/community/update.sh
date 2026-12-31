#!/bin/bash
# 새 글 더하기: bash update.sh 7   (지난 7일). 원본_커뮤니티모으기.tar.gz를 풀어 raw/와 hnold/가 있는 폴더에서 실행. 필요한 것: python3
set -e; N=${1:-7}; export DB_OUT=${DB_OUT:-./out/}; mkdir -p $DB_OUT
python3 collect.py bsky --days $N & python3 collect.py se --days $N & python3 collect.py hn & python3 collect.py lemmy --sort TopWeek --minutes ${LEMMY_MIN:-30} & wait
python3 prune.py; python3 parents.py; python3 stats.py
for n in bluesky lemmy stackexchange hackernews; do python3 build.py $n; done
