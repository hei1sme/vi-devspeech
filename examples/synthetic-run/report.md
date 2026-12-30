# Results

> **Synthetic speech. This only shows that the pipeline runs.**
> It does not say how well any model understands people.

> Only 2 speakers. Intervals over so few speakers are rough.

Test split only. Clips scored: whisper-large-v3-turbo 40, phowhisper-medium 40, qwen3-asr-1.7b 40. 95% bootstrap intervals over speakers and sentences.

## Models

| Model | WER | Term recall | Term recall, spaces ignored | WER, no-term sentences |
|---|---|---|---|---|
| whisper-large-v3-turbo | 10.9% [5.3%, 18.1%] | 70.3% [50.0%, 86.5%] | 73.4% [51.7%, 90.6%] | 3.2% [0.0%, 8.2%] |
| phowhisper-medium | 19.6% [11.2%, 27.9%] | 35.9% [18.2%, 54.8%] | 37.5% [19.4%, 56.5%] | 4.3% [0.0%, 13.3%] |
| qwen3-asr-1.7b | 8.2% [2.3%, 17.1%] | 76.6% [51.5%, 96.6%] | 81.2% [57.9%, 100.0%] | 2.1% [0.0%, 6.7%] |

## Which terms go wrong, before correction

Terms found / terms said.

| Group | whisper-large-v3-turbo | phowhisper-medium | qwen3-asr-1.7b |
|---|---|---|---|
| All terms | 45 / 64 (70%) | 23 / 64 (36%) | 49 / 64 (77%) |
| One word | 39 / 54 (72%) | 21 / 54 (39%) | 40 / 54 (74%) |
| Several words | 6 / 10 (60%) | 2 / 10 (20%) | 9 / 10 (90%) |
| In the glossary | 33 / 46 (72%) | 16 / 46 (35%) | 35 / 46 (76%) |
| Not in the glossary | 12 / 18 (67%) | 7 / 18 (39%) | 14 / 18 (78%) |
| Up to 4 letters | 12 / 14 (86%) | 7 / 14 (50%) | 12 / 14 (86%) |
| 5 to 7 letters | 11 / 20 (55%) | 7 / 20 (35%) | 14 / 20 (70%) |
| 8 letters or more | 22 / 30 (73%) | 9 / 30 (30%) | 23 / 30 (77%) |
| Kind: command | 0 / 2 (0%) | 0 / 2 (0%) | 2 / 2 (100%) |
| Kind: word | 45 / 62 (73%) | 23 / 62 (37%) | 47 / 62 (76%) |

What the models wrote for the terms they missed:

| Written instead | whisper-large-v3-turbo | phowhisper-medium | qwen3-asr-1.7b |
|---|---|---|---|
| Only possible Vietnamese syllables | 3 | 6 | 5 |
| Something else, often another English word | 14 | 34 | 7 |
| Right letters, wrong spacing | 2 | 1 | 3 |

**Missed by every model: 13** of the terms said. `backend`, `changelog` ×2, `django` ×2, `javascript`, `lint` ×2, `openapi` ×2, `pipeline`, `stack trace`, `state`

Every term that at least one model missed, most missed first, with what was written instead (the alignment is approximate). Each term is said only a few times, so this is a list of errors, not a ranking of difficulty.

| Term | whisper-large-v3-turbo | phowhisper-medium | qwen3-asr-1.7b |
|---|---|---|---|
| `changelog` | missed 2 of 2: `trên blog` | missed 2 of 2: `trên blog` | missed 2 of 2: `tranh lót`, `chainsaw` |
| `Django` | missed 2 of 2: `tân trang gồ`, `giang go` | missed 2 of 2: `rango`, `giang go` | missed 2 of 2, 1 after correction: `tân trang gô`, `jango` |
| `lint` | missed 2 of 2: `link` | missed 2 of 2: `lên`, `berlin` | missed 2 of 2: `liên` |
| `OpenAPI` | missed 2 of 2: `openapa`, `open api` | missed 2 of 2: `openrph`, `openrti` | missed 2 of 2: `open api` |
| `backend` | missed 2 of 2: `3 ken`, `backhand` | missed 2 of 2: `3 kem`, `beckham` | missed 1 of 2: `3 can` |
| `stack trace` | missed 2 of 2, 1 after correction: `stretch`, `stacktrace` | missed 2 of 2: `tweet`, `status` | missed 1 of 2: `stretch` |
| `git stash` | missed 2 of 2: `gistash`, `gitstats` | missed 2 of 2: `github`, `github startup` | ok |
| `JavaScript` | missed 1 of 2, 0 after correction: `java chấm vasccript` | missed 2 of 2, 0 after correction: `java chấm srip` | missed 1 of 2, 0 after correction: `java script` |
| `Pipeline` | missed 1 of 2: `pip light` | missed 2 of 2: `tablet`, `pap lại` | missed 1 of 2: `app lại` |
| `props` | missed 2 of 2: `cross`, `prost` | missed 2 of 2: `cross`, `box` | ok |
| `State` | missed 1 of 2: `tết` | missed 2 of 2, 1 after correction: `tết`, `stat` | missed 1 of 2: `tét` |
| `code` | ok | missed 2 of 2: `cốt` | ok |
| `commit` | ok | missed 2 of 2: `comment` | ok |
| `embedding` | ok | missed 2 of 2: `chính em setting`, `em setting` | ok |
| `endpoint` | ok | missed 1 of 2: `em poin` | missed 1 of 2: `employee` |
| `GitHub Actions` | ok | missed 2 of 2: `github action` | ok |
| `migration` | ok | missed 2 of 2, 0 after correction: `migratio`, `migraton` | ok |
| `pull` | ok | missed 2 of 2: `puun`, `puen` | ok |
| `TypeScript` | ok | missed 2 of 2, 1 after correction: `typesrip`, `thai chấm type chấm srip` | ok |
| `vector database` | ok | missed 2 of 2, 1 after correction: `fax tờ data base`, `vector data base` | ok |
| `flaky` | ok | missed 1 of 2: `flaki` | ok |
| `Refactor` | ok | ok | missed 1 of 2, 0 after correction: `rút factor` |
| `test` | ok | missed 1 of 4: `tết` | ok |

## Term correction

Sound threshold 0.85.

| Model | Term recall change (points) | Changes made | Clips better / worse |
|---|---|---|---|
| whisper-large-v3-turbo | +3.1 [+0.0, +9.4] | 3 | 2 / 0 |
| phowhisper-medium | +10.9 [+0.0, +21.4] | 12 | 7 / 0 |
| qwen3-asr-1.7b | +4.7 [+0.0, +12.1] | 3 | 3 / 0 |

| Model | Term recall after | In glossary: before → after | WER change (points) | Terms fixed / broken | No-term clips made worse |
|---|---|---|---|---|---|
| whisper-large-v3-turbo | 73.4% [53.3%, 89.7%] | 71.7% [50.0%, 91.7%] → 76.1% [52.9%, 95.0%] | -1.1 [-3.5, +0.0] | 2 / 0 | 0 of 8 |
| phowhisper-medium | 46.9% [25.0%, 66.7%] | 34.8% [13.6%, 57.7%] → 50.0% [22.7%, 72.9%] | -3.1 [-7.1, -0.2] | 7 / 0 | 0 of 8 |
| qwen3-asr-1.7b | 81.2% [57.7%, 96.9%] | 76.1% [45.5%, 100.0%] → 82.6% [55.0%, 100.0%] | -0.9 [-2.7, +0.0] | 3 / 0 | 0 of 8 |

No clip got worse.

## By speaker, before correction

| Model | Speaker | WER | Term recall |
|---|---|---|---|
| whisper-large-v3-turbo | synth-test-1 | 12.9% [7.6%, 19.5%] | 65.6% [45.8%, 83.9%] |
| whisper-large-v3-turbo | synth-test-2 | 8.9% [4.4%, 13.9%] | 75.0% [56.7%, 89.2%] |
| phowhisper-medium | synth-test-1 | 21.3% [14.7%, 28.8%] | 34.4% [15.2%, 53.6%] |
| phowhisper-medium | synth-test-2 | 17.8% [9.7%, 27.5%] | 37.5% [19.4%, 56.2%] |
| qwen3-asr-1.7b | synth-test-1 | 12.0% [6.2%, 19.8%] | 65.6% [42.9%, 83.8%] |
| qwen3-asr-1.7b | synth-test-2 | 4.4% [1.7%, 8.1%] | 87.5% [71.0%, 100.0%] |

## Memory and speed

One clip at a time, greedy decoding.

| Model | Licence | Device | Peak VRAM | Median time per clip | × real time |
|---|---|---|---|---|---|
| whisper-large-v3-turbo | MIT | NVIDIA GeForce RTX 4060 Laptop GPU | 1.84 GB | 248 ms | 14.1 |
| phowhisper-medium | BSD-3-Clause | NVIDIA GeForce RTX 4060 Laptop GPU | 1.74 GB | 539 ms | 7.7 |
| qwen3-asr-1.7b | Apache-2.0 | NVIDIA GeForce RTX 4060 Laptop GPU | 4.23 GB | 708 ms | 4.7 |
