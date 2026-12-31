# Opinion database

A comparison group for Off-Thread: 350,590 student and 243,469 non-student texts from 26 sources, kept apart by source. Nothing else in this repository reads it yet.

## Search

Python 3 is enough, with no packages to install.

```sh
python opinion-db/search.py '"cell phone" OR "cell phones"'
python opinion-db/search.py homework --group non-student --source debate-org-opinions
```

`--source debate-org-debates` covers all of its parts. The first run takes about 20 seconds and 800 MB of disk to build a local index that Git ignores. Search in the language of the source.

## Sources

One SQLite file per source in `sources/`. The two largest sources are split into numbered parts because GitHub rejects files over 100 MB. Each debate stays whole within one part. Every file uses the tables in [schema.sql](schema.sql).

| File | Contents | Student | Non-student | Language | License |
| --- | --- | ---: | ---: | --- | --- |
| `debate-org-comments-1` to `-3` | [Comments under debate.org debates, 2008-2018](https://zenodo.org/records/13887286) | 138,729 | 134,518 | en | CC BY-NC-SA 3.0 |
| `debate-org-debates-1` to `-5` | [debate.org debate rounds, 2007-2018](https://zenodo.org/records/13887286) | 129,661 | 70,402 | en | CC BY-NC-SA 3.0 |
| `persuade2` | [US essays, grades 6-12](https://github.com/scrosseye/persuade_corpus_2.0) | 13,145 | 0 | en | CC BY 4.0 |
| `debate-org-opinions` | [debate.org answers to questions, 2007-2017](https://zenodo.org/records/13887286) | 16,292 | 19,612 | en | CC BY-NC-SA 3.0 |
| `asap2` | [US test essays, grades 6-10](https://github.com/scrosseye/asap_2.0) | 9,747 | 0 | en | CC BY 4.0 |
| `ellipse` | [US English-learner essays, grades 8-12](https://github.com/scrosseye/ellipse-corpus) | 6,020 | 0 | en | CC BY 4.0 |
| `debate-org-polls` | [debate.org poll votes with a reason, 2007-2017](https://zenodo.org/records/13887286) | 19,009 | 13,832 | en | CC BY-NC-SA 3.0 |
| `covid-indonesia` | [University survey on COVID and remote classes, 2020](https://zenodo.org/records/20131298) | 7,894 | 0 | id | CC BY 4.0 |
| `dialls-europe` | [Classroom discussions, ages 14-15, seven countries](https://zenodo.org/records/4742176) | 4,477 | 1,750 | en, de, he, lt, pt | CC BY-NC-SA 4.0 |
| `uk-petitions` | [UK Parliament petitions, 2011-2026](https://petition.parliament.uk/) | 185 | 2,029 | en | OGL v3.0 |
| `tuwe-turkey` | [University English essays, before September 2019](https://data.mendeley.com/datasets/jhv9tgx2jy/1) | 329 | 0 | en | CC BY 4.0 |
| `seeflex-germany` | [High school English exams, 2021-2022](https://zenodo.org/records/16788492) | 467 | 0 | en | CC BY-NC-SA 4.0 |
| `cliau-spain` | [University survey on inclusive language, 2021-2025](https://zenodo.org/records/19442866) | 2,763 | 0 | es | CC BY 4.0 |
| `prism` | [Messages written to AI chatbots, 2023](https://huggingface.co/datasets/HannahRoseKirk/prism-alignment) | 197 | 1,054 | en | CC BY 4.0 |
| `future-tech-finland` | [High school texts on technology in 2035-2040](https://zenodo.org/records/7752466) | 418 | 0 | en | CC BY 4.0 |
| `generative-ai-liverpool` | [Student and staff survey on generative AI](https://zenodo.org/records/23118843) | 471 | 83 | en | CC BY 4.0 |
| `ai-video-preservice-teachers` | [Reflections on making videos with AI](https://zenodo.org/records/15876557) | 33 | 0 | en | CC BY 4.0 |
| `teacher-remarks-turkey` | [Discussion of hurtful teacher remarks](https://zenodo.org/records/25428390) | 87 | 80 | tr | CC BY 4.0 |
| `civil-comments` | [News site comments, 2016-2017](https://huggingface.co/datasets/google/jigsaw_unintended_bias) | 0 | 99 | en | CC0 |
| `ai-grading-gulf` | [University survey on AI grading, 2025](https://zenodo.org/records/19634109) | 325 | 0 | en | CC BY 4.0 |
| `environment-tijuana` | [Student interviews on city environment, 2024](https://zenodo.org/records/14975429) | 26 | 0 | en | CC BY 4.0 |
| `ai-reliance-software-masters` | [Interviews on relying on AI, 2026](https://zenodo.org/records/23856891) | 139 | 0 | en | CC BY 4.0 |
| `ai-grading-austria-finland` | [Feedback on AI essay grading](https://zenodo.org/records/21396767) | 87 | 0 | en | CC BY 4.0 |
| `chatgpt-disclosure-sweden` | [Should students disclose ChatGPT use, 2024](https://doi.org/10.17045/sthlmuni.30040633) | 40 | 0 | sv | CC BY 4.0 |
| `ai-rules-spain` | [AI rules wanted by students and teachers](https://zenodo.org/records/22736787) | 30 | 10 | es | CC BY 4.0 |
| `online-classes-us-2020` | [University experiences of online classes, 2020](https://zenodo.org/records/6055726) | 19 | 0 | en | CC0 |

Credit goes to the authors listed at each link. Files marked NC are for non-commercial use only, and an adapted version must keep the same license. UK petitions contain public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

Changes made to every source: texts were filtered and put into the shared tables. Texts by people who could not be placed in either group were left out, along with student ages and texts that state the author's own name, contact details or school. In `persuade2`, the Evidence, Lead and Concluding Statement segments were left out, but the full essay is in `text`. Member-by-member issue lists from debate.org were left out.

## Main columns in `posts`

| Column | Meaning |
| --- | --- |
| `grp` | `학생` (student) or `비학생` (non-student) |
| `grp_basis`, `grp_confidence` | Why the text was placed in that group, and how sure that is |
| `context_id` | The question, prompt or discussion the text answers, in `contexts` |
| `own_stance` | `support`, `oppose` or `neutral`, only when the author chose it. Empty means unknown, not neutral. When `own_stance_basis` is `debate_side`, it is the side taken in a debate and may differ from the author's real view. |
| `same_text_count` | How many identical copies were merged |

`post_links` holds replies. Its `target_id` is empty when the other text was left out. The `propositions`, `axes`, `axis_scores` and `stance_labels` tables are empty, ready for later analysis.

## Limits

- **Many texts have no stance.** They need a `support`, `oppose`, `neutral` or `unresolved` label for a specific target before they can be compared with comments under the [demo contract](../docs/CONTRACT.md).
- **Neither group is a representative sample.** Many texts are school assignments or survey answers, not comments.
- **Debate.org groups rest on unverified profile ages.** Ages 13 to 18 count as student and 25 or older as non-student.
- **Filtering is by keyword.** Some sensitive text or names of other people can remain. Delete a row if someone asks.
- **Years are often missing.** Do not treat an empty `year` as recent.

## Not included

Sources with no stated reuse terms, sources that need author credit for every text, and the 2004 Blog Authorship Corpus, which is limited to non-commercial research and contains personal writing by minors.
