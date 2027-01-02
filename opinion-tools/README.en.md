# opinion-tools

[한국어](README.md)

**Give it a discussion, and it finds opinions that are common outside but missing from that discussion, and shows them as real comments.**

A reader of one thread cannot easily notice the views that never appear in it. This Python code collects comments from several communities, scores them, and estimates how the whole country would split on the issue. That gives a picture of opinion outside the thread. It compares the thread with that picture, finds the opinions that are **absent** or **lacking**, and returns real comments that express them. It can also return only the **representative comments** that match the estimated split.

| Basis | What it returns |
|---|---|
| `absent` | Opinions found outside that have no comment in this thread |
| `lacking` | Opinions in this thread at less than half of their share outside |
| `us` | Representative comments that follow the estimated US split |
| `community` | The split and comments of each community separately |

Choose one basis, then stack as many [filters](#7-stack-filters) on it as you like.

This page explains the whole system. You do not need to open the subfolders to follow it. Nothing else in this repository calls this code yet.

## What goes in and what comes out

| Input | Example |
|---|---|
| Issue | Should US gun control be stricter? |
| Axes, each with a low (-1) and a high (+1) end | Stance: against to for. Aggressiveness: mild to aggressive |
| Comments in the thread | 10 invented comments, all in support |
| Basis and filters | `absent`, no filters |

The output is the region missing from the thread and comments that belong to it. Run this example from the repository root. It needs numpy, but no AI and no extra data.

```sh
pip install numpy
python3 opinion-tools/scoring/example.py
```

**The comments in this example are invented.** The vote counts behind the estimate are real totals.

### Absent opinions

| Missing region | Outside | This thread | Expected if it matched | Probability of chance |
|---|--:|--:|--:|--:|
| Stance: against | 45.6% | 0 of 10 | 4.6 | 0.6% |

| Stance | Aggressiveness | Comment from this region |
|--:|--:|---|
| -1.0 | 0.0 | The laws we already have are not enforced, so new ones will not help. |
| -1.0 | -1.0 | Rural police can be an hour away. People there need a way to defend themselves. |
| -0.5 | -1.0 | I doubt another federal law would change much. |
| -1.0 | +1.0 | Hands off. It is a right and you do not get to vote it away. |
| -1.0 | +0.5 | Criminals ignore the rules, so you only disarm everyone else. |

With the filter `{'axes': {'aggression': 'low'}}`, only the second and third comments remain.

### The country as a whole

With the basis `us` and a request for 8 comments, these 8 of the 13 collected comments follow the estimated split:

| Stance | Aggressiveness | Comment |
|--:|--:|---|
| +1.0 | -1.0 | Background checks should cover every sale, including private ones. |
| +0.5 | -0.5 | I lean toward tighter rules, mostly for high-capacity magazines. |
| +1.0 | +1.0 | How many more times do we have to watch this before Congress grows a spine? |
| +1.0 | 0.0 | Safe storage laws are the least we can ask of gun owners. |
| -1.0 | -1.0 | Rural police can be an hour away. People there need a way to defend themselves. |
| -1.0 | +0.5 | Criminals ignore the rules, so you only disarm everyone else. |
| -1.0 | 0.0 | The laws we already have are not enforced, so new ones will not help. |
| 0.0 | -1.0 | I can see both sides and would like better data first. |

| Result | Value |
|---|--:|
| Support in the community posts | 50.8% |
| Estimated US support | 50.6% |
| 95% range of the estimate | 11.9% to 88.6% |
| Support among the selected comments that take a side | 4 of 7 (57.1%) |

Comments come in whole numbers, so a small selection differs slightly from the estimate.

## How it works

```mermaid
flowchart TD
    A["1. Collect community posts on an issue"] --> B["2. Score each post on the axes"]
    B --> C["3. Count support and opposition per community"]
    C --> D["4. Estimate US support and its 95% range"]
    B --> X["Embedding difference between supporting and opposing posts"]
    X --> D
    B --> E["Pool of scored comments"]
    D --> F["5. Select comments that match the estimate"]
    E --> F
    F --> G["Representative comments (us)"]
    D --> H["6. Compare with the thread"]
    E --> H
    T["The thread you supply"] --> H
    H --> M["Absent opinions<br>Lacking opinions"]
    G --> Z["7. Stack filters"]
    M --> Z
```

### 1. Collect

Posts are found with neutral search words, so that the words themselves do not favor a side. The same number is drawn at random from each community. Bots, bare links, repeated posts and copied slogans are removed. Estimates use Bluesky, Hacker News and Nostr. Truth Social is left out by default because its terms restrict automated collection. Writer names are not stored.

Code: [`collection/community/`](collection/community/), and `find()` in [`corrected_points.py`](scoring/corrected_points.py)

### 2. Score

A language model reads each post and gives it one of five values from -1 to +1 on every axis. `0` means the middle. `null` means the post does not say. The model is not told which community a post came from. The axes are an input and can be anything, but one of them has to be support against opposition.

Code: [`opinion_points.py`](scoring/opinion_points.py)

### 3. Count

Only posts that take a side count toward the support share. For guns the counts are 37 supporting of 52 on Bluesky, 18 of 32 on Hacker News and 6 of 36 on Nostr. Many posts can be read for stance alone to make these counts larger, without scoring them on the other axes.

Code: `counts()` in [`corrected_points.py`](scoring/corrected_points.py), and the totals in [`counts_after.json`](calibration/more-posts/counts_after.json)

### 4. Estimate US opinion

Posts in a community lean away from public opinion. We learn this lean from 179 issues that have polls and apply it to new issues. **Nobody labels a side as progressive or conservative.** The axis that moves with the lean is found in the embeddings of the posts.

**① Turn posts into vectors.** The sentence embedding model all-MiniLM-L6-v2 maps each post $a$ to a 384-dimensional unit vector $u_a$. With $P_i$ and $N_i$ the supporting and opposing posts on issue $i$:

$$
x_i = \frac{1}{|P_i|}\sum_{a\in P_i} u_a - \frac{1}{|N_i|}\sum_{a\in N_i} u_a
$$

The topic is present in both means and cancels out. What remains is the direction that separates the two sides.

**② Find the axis of the lean.** In community $c$, $k_{ic}$ of the $n_{ic}$ posts that take a side support the issue, and $p_i$ is the support in the poll. The lean $y_{ic}$ is approximated by a rank-one model.

$$
y_{ic} = z_{ic} - \mathrm{logit}(p_i) \approx (x_i^\top w)v_c,\qquad z_{ic} = \mathrm{logit}\frac{k_{ic}+0.5}{n_{ic}+1}
$$

Here $w$ is an axis in the embedding space and $v_c$ is how strongly community $c$ leans along it. With the issues stacked as rows of $X$ and $Y$, $w$ is the first left singular vector of $X^\top Y$. Among unit vectors, it gives the largest cross-product between $Xw$ and $Y$. We fit $v_c$ by least squares (PLS with one component). There are more dimensions (384) than issues, so learning every coefficient separately would overfit. That is why the model is limited to one axis.

**③ Combine it with the support rates.** The $z_{ic}$ of the three communities and the lean predicted by the axis enter a ridge regression that predicts the poll.

$$
\mathrm{logit}(\hat p_i) = \sum_c a_c z_{ic} + \sum_c b_c (x_i^\top w)v_c
$$

$$
(\hat a,\hat b) = \arg\min_{a,b} \sum_i \left(\mathrm{logit}(p_i) - \mathrm{logit}(\hat p_i)\right)^2 + \lambda\left(\lVert a\rVert^2+\lVert b\rVert^2\right)
$$

The variables are scaled before the penalty is applied. The main reason the estimates sit closer to 50% than the support rates do is not the penalty. Support rates in posts are only weakly related to polls (correlations of 0.24 to 0.43 by community), so the least-squares coefficients $a_c$ are small even with almost no penalty: 0.10, 0.16 and 0.01.

The main job of the penalty $\lambda$ is to keep the coefficients stable. The three lean terms are all $x_i^\top w$ times a constant $v_c$, so they carry almost the same information, and without a penalty the coefficients $b_c$ swing widely. With almost no penalty ($\lambda=10^{-6}$) the mean error is similar, 15.2 points instead of 15.1. Estimates change by 1.8 points on average and by up to 12 points for a single issue.

There is no intercept, so swapping support and opposition turns the estimate into exactly $1-\hat p$.

**④ Cross-validate by cluster.** Similar issues form one cluster, for example the 6 issues about guns. $\lambda$ is the value with the smallest error when whole clusters are left out. To estimate a new issue, the clusters on the same topic are left out and $w$, $v$, $a$ and $b$ are learned again, so the code never sees the poll that would be the answer.

**⑤ 95% range.** The errors $|\mathrm{logit}(p_i)-\mathrm{logit}(\hat p_i)|$ from step ④ are sorted, and the $\lceil 0.95(m+1)\rceil$-th smallest is the half-width. $m$ is the number of issues used for learning.

If there are fewer than three supporting or three opposing posts, or the embedding model is not installed, $x_i=0$ and only the support rates are used. The result then says `axis_used: false`.

Code: [`model.py`](calibration/embedding-axis/model.py), called by `estimate()` in [`corrected_points.py`](scoring/corrected_points.py)

### 5. Select representative comments

1. The requested number is split into support and opposition by the estimate. Comments in the middle keep the share they had in the collected posts.
2. Within each side, comments are picked one at a time so that the scores on the other axes and the mix of communities stay as close as possible to all collected comments on that side.
3. If one side has too few comments, fewer are returned. Comments are never invented or copied to fill a gap. With a `filler`, an AI reads more posts only when there is a shortage.
   - For $n$ requested comments and an estimated support share $\hat p$, $n\hat p$ supporting and $n(1-\hat p)$ opposing comments are needed. If enough scored comments exist on both sides, no AI is called.
   - Otherwise only the missing side is read, and reading stops once the needed number is reached. Posts already collected by the word rules are read first. Their side can be wrong, so they are not counted until they are scored.
   - If every post has been read and there are still too few, fewer comments are returned at the same split and marked as short. Comments added this way never enter the estimated split ([FILL.md](scoring/FILL.md), Korean).
   - For the 22 prepared issues, a request for 10 comments needs no AI at all. For 30, only religion in public schools is short, by 4 supporting comments. For 100, 21 issues are short.

Code: [`representative_comments.py`](scoring/representative_comments.py) collects and scores on request. [`prepared_samples.py`](scoring/prepared_samples.py) picks from comments scored in advance and needs no AI when the issue and axes match.

### 6. Find what the thread is missing

A scored comment is a point with one coordinate per axis. We look for **regions** with many outside points and few points from the thread. On the screen such a region becomes the red box.

1. Outside comments are weighted so that their split equals the estimate from step 4. Comments from this thread are removed from the outside set.
2. A region is a stance (against, middle, for) combined with at most two other axes, for example against + mild + gives evidence. Every possible region is checked.
3. A region is a candidate if its outside share $x$ is at least 5% and its share in the thread $y$ is less than half of that. With no comments it is **absent**, with one or more it is **lacking**.
4. A log-likelihood ratio measures how unusual the gap is for $m$ comments. Up to three regions that do not overlap are kept, largest first.

$$
\Lambda = m\left(y\ln\frac{y}{x}+(1-y)\ln\frac{1-y}{1-x}\right)
$$

**Gaps that may be chance are held back.** In a short thread almost any opinion can look missing. We therefore simulate 2,000 threads drawn at random from outside and record the largest $\Lambda$ over all regions each time. A real region enters `regions` only if its $\Lambda$ is in the top 5% of those values. The others go to `unsure`, without comments.

`any_ratio` tells whether the finding survives an error in the estimated split. It is `true` if the share in the thread stays below half of the outside share at both ends of the 95% range.

Code: [`comparison.py`](scoring/comparison.py)

### 7. Stack filters

Only comments that pass every filter remain.

| Filter | Example | In the current samples |
|---|---|---|
| Stance, emotion, evidence, aggressiveness | `{'axes': {'emotion': 'low', 'evidence': [0, 1]}}` | Works |
| Same side as the thread's majority, or the opposite side | `{'side': 'opposite'}` | Works |
| Community | `{'community': 'hackernews'}`, `{'not_community': 'nostr'}` | Bluesky, Hacker News, Nostr |
| Year | `{'years': [2026, 2026]}` | 2025 and 2026 |
| Length in characters | `{'length': [0, 200]}` | Works |
| Reason tag | `{'tags': 'emergency contact'}` | No values yet |
| Student or not | `{'group': '학생'}` (student) | No values yet |

Common combinations have names. `preset='calm_opposite'` means the opposite side, not aggressive, with at least some evidence.

- **A filtered result is no longer the national split.** `is_us_estimate` becomes `false`. Length is the exception, because the split is kept while choosing.
- Community, year and student filters change what the thread is compared with. The split is then counted from the chosen posts instead of estimated, and fewer than 20 counted posts are reported as insufficient data.
- `left` records how many comments remain after each filter. Each issue has only 45 to 116 scored comments, so three filters may leave very few.

Every field is described in [COMPARISON.md](scoring/COMPARISON.md) (Korean).

### Collect issues and comments for both sides

To have enough comments on both sides, the code collects issues and up to 100 supporting and 100 opposing posts per issue with almost no AI.

| Step | What it does | AI |
|---|---|---|
| List issues | Groups 21,985 debate-site titles that ask what "should" be done and keeps the 121 issues with at least 300 community posts | None |
| Sort by side | Applies one rule file of word combinations per issue | One call to write the rules, one per revision |
| Pick 100 per side | Removes near copies and mixes communities. Gaps are filled with debate-site posts whose authors chose a side themselves | None |
| Check | Reads a few posts per side. A side is used if more than 50% are right | 5 to 30 posts per side |

So far this gives 4,088 posts on 43 issues. Twelve issues have at least 50 posts on both sides.

| Issue | Support | Oppose |
|---|--:|--:|
| Legalize marijuana | 100 | 100 |
| Stricter gun laws | 100 | 100 |
| Legal same-sex marriage | 100 | 100 |
| Keep the death penalty | 100 | 100 |
| Legal abortion | 100 | 100 |
| Government health coverage for all | 100 | 100 |
| Abolish homework | 97 | 100 |
| More nuclear power | 100 | 94 |
| Cut taxes | 69 | 66 |
| Deport undocumented immigrants | 100 | 57 |
| Raise tariffs | 52 | 100 |
| Legalize all drugs | 96 | 50 |

The other 31 issues have fewer than 50 posts on at least one side. Of the 86 sides, 18 reached 100 posts and 26 have fewer than 20. The count and accuracy for every issue are in the [results table](calibration/fill/README.md) (in Korean).

On the 40 newly added issues, 318 of the 431 posts read (74%) matched the side they were picked for. Only 5 to 7 posts were read per side, so the figure for any one side is rough. Support for war with Iran and support for the US as world police did not pass the bar. The bar is 50% because wrong posts are dropped later, when the posts are scored. The collected posts are not scored on the four axes yet and never enter the estimated split.

Formats: [COLLECT.md](scoring/COLLECT.md). Test results: [calibration/fill](calibration/fill/README.md). Both are in Korean.

## How accurate it is

We estimated 179 issues, each time leaving out the whole cluster of similar issues, and compared the results with published polls.

| Method | Mean absolute error |
|---|--:|
| Community posts without correction | 25.6 percentage points |
| Answering 50% for every issue | 17.4 percentage points |
| Previous formula (a person labels the progressive side) | 15.6 percentage points |
| **Current formula (support rates + embedding axis)** | **15.1 percentage points** |
| Ridge on support rates alone, without the axis | 14.9 percentage points |

- **The embedding axis did not reduce the error.** The last three methods are about equally accurate, and the difference from the previous formula (-0.5 points, 95% range -1.3 to 0.5) may be chance. The advantage of the current formula is not accuracy. It is that nobody has to label a side as progressive or conservative.
- It is 2.3 points more accurate than answering 50% every time (95% range 0.9 to 3.4).
- **It cannot say with confidence which side has the majority.** The 95% range contained the poll for 171 issues (95.5%), but it is 75 points wide on average. For all 179 issues the range includes 50%. Always show the range with the estimate.
- It cannot fix issues on which the communities differ strongly from the public. For limits on transgender athletes the poll is 81.5% and the estimate 32.4%.

### Does it find what is missing?

We treated the scores of 20 issues as the truth and drew 240 artificial threads of each size from them.

| Comments | Nothing missing, but reported absent | Nothing missing, but reported lacking | Found when one side was removed | Found when one side was cut to a quarter |
|--:|--:|--:|--:|--:|
| 10 | 4.2% | 5.0% | 96.3% | 45.8% |
| 20 | 5.0% | 3.7% | 100% | 68.3% |
| 40 | 7.1% | 6.2% | 100% | 87.5% |
| 80 | 5.4% | 6.2% | 100% | 94.2% |

- False reports stay near the 5% target.
- **This test assumes that the scores and the estimated split are right.** Scoring mistakes or a wrong estimate will cause more errors in practice. Filtered comparisons were not measured separately.

### What we found about the embedding axis

- Although no side was labeled, the axis correlates 0.44 with our progressive label. Its cross-validated $R^2$ for the lean is 0.12 (permutation test, q = 0.0025 after correction for multiple comparisons).
- An axis learned from 103 issues also predicted the lean on 76 new issues, with an $R^2$ of 0.09 (p = 0.001). It was not confirmed on the 22 issues whose topics do not overlap with the learned ones ($R^2$ 0.01, p = 0.19).

Full results are in [RESULT.md](data/issue-matrix/embedding/RESULT.md) (Korean).

## What to keep in mind

- **"Missing" means missing compared with the community comments we collected.** It may only reflect a difference in atmosphere between the thread and those communities. Always show what the thread was compared with.
- An "opinion" here is a region of axis scores. Which reasons are missing can only be told once reason tags are supplied.
- The thread and the samples must be scored by the same AI with the same rubric. Otherwise a difference in scoring looks like a missing opinion.
- An empty `regions` does not mean that nothing is missing. It means that the number of comments cannot rule out chance.
- **Only the balance of support and opposition is corrected.** Aggressiveness, emotion, evidence and every other axis keep the distribution of the collected comments.
- Claude read and labeled the posts once. No person has checked those labels.
- The comments are in English and the polls are American. The result says nothing about other countries.
- "Representative" refers to the scores. It does not promise that every reason people give is covered.
- Scoring new posts with a real AI connected has not been run from start to finish. That path was checked with made-up answers.

## Data

| Data | In this repository |
|---|---|
| 19,194 opinions by UK adults, with the agreement each writer chose | Full text |
| 24,574 posts and comments from five openly licensed forums | Full text |
| Hacker News, Bluesky, Nostr and Lemmy posts | Ids and a script that fetches the texts again |
| Reddit and Marginal Revolution posts | Ids, counts per issue and a fetch script for each |
| Poll values and support rates by population group | Values only |
| The scored comments that step 5 selects from | Not included, because they contain texts we may not redistribute |

Columns, licenses and examples are in the [data README](data/README.md).

## Run it on real comments

```python
import sys; sys.path.insert(0, 'opinion-tools/scoring')
from prepared_samples import Samples
from comparison import compare

samples = Samples('SAMPLE_FOLDER')                # comments scored in advance, one file per issue
result = compare(samples, 'absent', topic, axes, comments, issue='guns',      # comments: the thread, with axis scores
                 filters={'axes': {'aggression': 'low'}})                     # no AI needed if the axes match the sample

result['regions']          # missing regions: box, shares outside and in the thread, probability of chance
result['points']           # comments from those regions, with text, scores and source
result['left']             # how many comments remain after each filter
result['is_us_estimate']   # whether the split of the selected comments may be called a US estimate
```

All four bases return the same fields. If you only need representative comments, `samples.serve(topic, axes, 40, issue='guns')` still works. Comments without scores are scored if you pass `ask`.

`comparison.py` works only on issues with a prepared sample. For representative comments on any other issue, `run(topic, axes, count, ask, db_dir)` in `representative_comments.py` performs all five steps. It needs the community databases and `ask`, a function that sends a prompt to a language model and returns the answer. To use the embedding axis on a new issue, download the model (90 MB) once.

```sh
pip install onnxruntime tokenizers
python3 opinion-tools/calibration/embedding-axis/embedder.py
```

Tests use invented comments and run without an AI:

```sh
cd opinion-tools/scoring
python3 test_opinion_points.py
python3 test_corrected_points.py
python3 test_representative_comments.py
python3 test_prepared_samples.py
python3 test_comparison.py
python3 test_stance_rules.py
python3 test_pick_sides.py
python3 test_issue_list.py
python3 test_fill.py
```

## Where to find details

You only need these to change or check a part. Notes marked * are in Korean, as are the code comments and some identifiers.

| Folder | What it holds | Details |
|---|---|---|
| `scoring/` | Scoring, correction, selection, missing opinions, filters and group statistics | [Formats and commands](scoring/README.md), [bases and filters](scoring/COMPARISON.md)\*, [correction](scoring/CORRECTED.md)\*, [selection](scoring/REPRESENTATIVE.md)\*, [filling gaps](scoring/FILL.md)\*, [collecting both sides](scoring/COLLECT.md)\* |
| `calibration/` | The formula and the experiments that led to it, and the [test of missing opinions](calibration/missing-opinions/evaluate.py) | [Current formula](calibration/embedding-axis/METHOD.md)\*, [previous formula](calibration/composition/METHOD.md)\*, [papers](calibration/evidence/METHOD_PAPERS.md)\* |
| `data/` | Public databases and the issue matrix | [Data](data/README.md), [embedding axis tests](data/issue-matrix/embedding/RESULT.md)\*, [evaluation of the previous formula](data/issue-matrix/REPORT.md)\* |
| `collection/` | Scripts that build one database per source | [Collection](collection/README.md) |
