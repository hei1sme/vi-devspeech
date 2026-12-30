# Which English terms do local speech models miss in Vietnamese developer speech?

Technical report, version 0.1. Section 4 shows which results exist so far. Its tables are filled by `devspeech paper` from saved files, never typed by hand.

## 1. Question

> When a developer dictates in Vietnamese mixed with English programming terms, **which terms do local
> speech models get wrong, and does correcting them with the user's own glossary help without harming
> other text?**

The agent that receives the text needs exactly those terms. Overall word error rate hides them, because
most of a sentence is still right. Existing data and tools are compared in
[related-work.md](related-work.md).

### How the question will be answered

These rules were written on 2026-12-30, before any human recording. They apply to each model separately.

| Part | Measure | How it will be read |
|---|---|---|
| Which terms | Term recall by group, and the list of missed terms with what was written instead | Groups are compared with their counts shown. Single terms are listed, not ranked: each is said only a few times |
| Does it help | Change in term recall on the same clips | "Helps" only if the whole 95% interval is above zero |
| Does it harm | Terms broken, clips that got worse, and changes in 1,978 ordinary sentences | Every case is shown. Zero cases means "none seen", not "harmless" |

If the interval includes zero, the answer is "not shown with this data". Three models are tested without
a correction for multiple comparisons, so one model just above zero is weak evidence.

## 2. Data

- **Test sentences:** 80 requests, 121 marked English terms; 19 of the sentences have no English term. 20
  other sentences are only for tuning. They were written for this project with the help of an AI
  assistant and are read aloud.
- **Glossary:** 94 terms with forms a recogniser might write, made before any model was run. Some test
  terms are missing from it on purpose.
- **Ordinary text for the harm check:** the 1,978 distinct Vietnamese transcripts of
  [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0, revision `70bb2e8`).
- **Speakers:** the first will be the author. Section 4 names the speakers it covers.

Rules for spelling, numbers and splits are in [conventions.md](conventions.md).

## 3. Method

1. **Recognise.** Whisper large-v3-turbo, PhoWhisper-medium and Qwen3-ASR-1.7B, with pinned versions
   ([models.py](../devspeech/models.py)), one clip at a time, greedy decoding.
   Whisper's usual retry when it starts to repeat itself is not used. The models are told that the language is Vietnamese and get no hints about vocabulary.
2. **Normalise.** The reference and the output go through the same function, so `package.json` and
   "package chấm json" are equal ([text.py](../devspeech/text.py)).
3. **Score.** Word error rate, and the share of marked terms that appear exactly. Intervals are 95%
   bootstrap, resampling speakers and sentences ([score.py](../devspeech/score.py)).
4. **Correct.** Three rules in order: same letters with other spacing or case, a form listed in the
   glossary, then similar sound. The sound rule skips word groups made only of possible Vietnamese
   syllables. Its threshold, 0.85, was fixed before the test ([correct.py](../devspeech/correct.py),
   [how it was checked](synthetic-run.md#choosing-the-sound-threshold)).
5. **Score again** on the same clips, and run the correction on the ordinary text.

## 4. Results

### Harm on ordinary text

<!-- harm:start -->

At sound threshold 0.85, the correction changed **6 of 1,978** ordinary sentences. Every change:

| Before | After | Rule | Times |
|---|---|---|---|
| `Deception` | `exception` | sound | 1 |
| `Jon` | `join` | sound | 1 |
| `Las` | `class` | sound | 2 |
| `Ranch` | `branch` | sound | 1 |
| `las` | `class` | sound | 2 |

<!-- harm:end -->

Two limits: this is written text, not recogniser output, and the same sentences were used to confirm the
threshold, so this is not an independent test.

### Human speech

<!-- results:start -->

> These results describe **one speaker only** (hei). The intervals cover the choice of sentences, not other people.

Test split only. Clips scored: whisper-large-v3-turbo 80, phowhisper-medium 80, qwen3-asr-1.7b 80. 95% bootstrap intervals over speakers and sentences.

### Models

| Model | WER | Term recall | Term recall, spaces ignored | WER, no-term sentences |
|---|---|---|---|---|
| whisper-large-v3-turbo | 70.8% [17.2%, 175.3%] | 38.8% [28.7%, 48.4%] | 39.7% [29.2%, 49.6%] | 9.7% [5.3%, 14.7%] |
| phowhisper-medium | 28.4% [23.6%, 33.3%] | 12.4% [6.7%, 18.8%] | 13.2% [7.4%, 19.6%] | 7.2% [3.5%, 12.6%] |
| qwen3-asr-1.7b | 18.0% [14.1%, 21.7%] | 39.7% [29.9%, 50.0%] | 43.0% [32.8%, 53.1%] | 7.2% [2.7%, 12.4%] |

**whisper-large-v3-turbo ran away** on sentence 022 (443 errors): the output is more than twice as long as what was said. Without it, WER is 20.4% [16.3%, 24.8%].

### Which terms go wrong, before correction

Terms found / terms said.

| Group | whisper-large-v3-turbo | phowhisper-medium | qwen3-asr-1.7b |
|---|---|---|---|
| All terms | 47 / 121 (39%) | 15 / 121 (12%) | 48 / 121 (40%) |
| One word | 46 / 108 (43%) | 13 / 108 (12%) | 44 / 108 (41%) |
| Several words | 1 / 13 (8%) | 2 / 13 (15%) | 4 / 13 (31%) |
| In the glossary | 28 / 75 (37%) | 5 / 75 (7%) | 27 / 75 (36%) |
| Not in the glossary | 19 / 46 (41%) | 10 / 46 (22%) | 21 / 46 (46%) |
| Up to 4 letters | 16 / 31 (52%) | 7 / 31 (23%) | 15 / 31 (48%) |
| 5 to 7 letters | 18 / 42 (43%) | 5 / 42 (12%) | 20 / 42 (48%) |
| 8 letters or more | 13 / 48 (27%) | 3 / 48 (6%) | 13 / 48 (27%) |
| Kind: command | 0 / 2 (0%) | 0 / 2 (0%) | 1 / 2 (50%) |
| Kind: file | 1 / 6 (17%) | 0 / 6 (0%) | 1 / 6 (17%) |
| Kind: name | 2 / 2 (100%) | 0 / 2 (0%) | 0 / 2 (0%) |
| Kind: word | 44 / 111 (40%) | 15 / 111 (14%) | 46 / 111 (41%) |

What the models wrote for the terms they missed:

| Written instead | whisper-large-v3-turbo | phowhisper-medium | qwen3-asr-1.7b |
|---|---|---|---|
| Only possible Vietnamese syllables | 17 | 65 | 34 |
| Something else, often another English word | 52 | 41 | 35 |
| Right letters, wrong spacing | 1 | 0 | 4 |
| Lost in runaway output | 4 | 0 | 0 |

**Missed by every model: 57** of the terms said. `async`, `await`, `backend`, `bug`, `cache`, `changelog`, `checkpoint`, `clone`, `commit` ×2, `conflict`, `coverage`, `dark mode`, `database`, `debug`, `deploy`, `docstring`, `dropdown`, `dropout`, `edge case`, `embedding`, `epoch` ×2, `fine-tune`, `flaky`, `github actions`, `join`, `key`, `learning rate`, `lint`, `migration`, `mock`, `modal`, `model`, `nginx`, `node_modules`, `npm run build`, `null` ×2, `orders.csv`, `package.json`, `pipeline`, `prompt`, `pull request`, `push`, `react`, `rebase`, `repo`, `rollback`, `sql`, `tailwind`, `test`, `type hint`, `typescript`, `user`, `utils.py`, `vector database`

Every term that at least one model missed, most missed first, with what was written instead (the alignment is approximate). Each term is said only a few times, so this is a list of errors, not a ranking of difficulty.

| Term | whisper-large-v3-turbo | phowhisper-medium | qwen3-asr-1.7b |
|---|---|---|---|
| `test` | missed 1 of 4: `tết` | missed 4 of 4: `tét`, `tết`, `tép` | missed 2 of 4: `tết` |
| `commit` | missed 2 of 2: `comic`, `con mic` | missed 2 of 2: `của mít`, `con mít` | missed 2 of 2: `viết`, `con bit` |
| `epoch` | missed 2 of 2: `ebook`, `e box` | missed 2 of 2: `bà ấy í bóp`, `ipod` | missed 2 of 2: `e book`, `ebot` |
| `null` | missed 2 of 2: `nuôi` | missed 2 of 2: `nhun`, `nung` | missed 2 of 2: `nùn`, `luôn` |
| `migration` | missed 2 of 2: `with my registration`, `meration` | missed 2 of 2: `marilyn`, `marina` | missed 1 of 2: `emulation` |
| `push` | missed 1 of 2: `boost` | missed 2 of 2: `búa`, `bú` | missed 2 of 2: `bối`, `búa` |
| `async` | missed 1 of 1: `asean` | missed 1 of 1: `chảy a dì` | missed 1 of 1, 0 after correction: `asin` |
| `await` | missed 1 of 1, 0 after correction: `away` | missed 1 of 1: `quay` | missed 1 of 1, 0 after correction: `away` |
| `backend` | missed 1 of 1: `bác em` | missed 1 of 1: `bắt em` | missed 1 of 1: `bác em` |
| `bug` | missed 1 of 1: `mất` | missed 1 of 1: `mất` | missed 1 of 1: `mất` |
| `cache` | missed 1 of 1: `case` | missed 1 of 1: `case` | missed 1 of 1: `khe` |
| `changelog` | missed 1 of 1: `trên log` | missed 1 of 1: `trên lớp` | missed 1 of 1: `chân lót` |
| `checkpoint` | missed 1 of 1: `checkboy` | missed 1 of 1: `lu chết bôi` | missed 1 of 1: `chất bôi` |
| `Clone` | missed 1 of 1: `loan garibald` | missed 1 of 1: `loan các rái bô` | missed 1 of 1: `lên` |
| `conflict` | missed 1 of 1: `có có có có có có có có có có có có có c…` | missed 1 of 1: `công lý` | missed 1 of 1: `công việc` |
| `coverage` | missed 1 of 1: `covid` | missed 1 of 1: `khu vực` | missed 1 of 1: `covid` |
| `dark mode` | missed 1 of 1: `đốt mâu` | missed 1 of 1: `đốt mẫu` | missed 1 of 1: `đốt mau` |
| `database` | missed 1 of 1: `natabay` | missed 1 of 1: `chỉ nên ta bay` | missed 1 of 1: `data bay` |
| `Debug` | missed 1 of 1: `thì bắt` | missed 1 of 1: `khi bốc` | missed 1 of 1: `thì bất` |
| `deploy` | missed 1 of 2: `deloitte` | missed 1 of 2: `điều lôi` | missed 1 of 2: `điều loi` |
| `docstring` | missed 1 of 1: `dotstring` | missed 1 of 1: `rock tranh` | missed 1 of 1: `chấm string` |
| `dropdown` | missed 1 of 1: `drop down` | missed 1 of 1: `rớt đau` | missed 1 of 1: `rúp đau` |
| `dropout` | missed 1 of 1: `rockout` | missed 1 of 1: `rock ạo` | missed 1 of 1, 0 after correction: `drop out` |
| `edge case` | missed 1 of 1: `sk` | missed 1 of 1: `xk` | missed 1 of 1: `xk` |
| `embedding` | missed 1 of 1: `em biết định` | missed 1 of 1: `em biết đinh` | missed 1 of 1, 0 after correction: `em bedding` |
| `file` | missed 1 of 4: `có có có có có có có có có có có có có c…` | missed 1 of 4: `filebunkett` | missed 1 of 4: `pha` |
| `Fine-tune` | missed 1 of 1: `file tool` | missed 1 of 1: `phay thu hút` | missed 1 of 1: `file tôi` |
| `flaky` | missed 1 of 1: `gaskey` | missed 1 of 1: `lát kỳ` | missed 1 of 1: `lasky` |
| `GitHub Actions` | missed 1 of 1: `github action` | missed 1 of 1: `gích hoặc action` | missed 1 of 1: `kết thúc action` |
| `join` | missed 1 of 1: `bị cho anh` | missed 1 of 1: `cho ăn` | missed 1 of 1: `cho anh` |
| `key` | missed 1 of 1: `hãy subscribe cho kênh ghiền mì gõ để kh…` | missed 1 of 1: `phi` | missed 1 of 1: `kỳ` |
| `learning rate` | missed 1 of 1: `golan ray` | missed 1 of 1: `gờ rừng rây` | missed 1 of 1: `lần ray` |
| `lint` | missed 1 of 1: `link` | missed 1 of 1: `lin` | missed 1 of 1: `link` |
| `main` | missed 1 of 2: `có có có có có có có có có có có có có c…` | missed 2 of 2: `mang`, `men` | ok |
| `mock` | missed 1 of 1: `mốc` | missed 1 of 1: `mót` | missed 1 of 1: `mốt` |
| `modal` | missed 1 of 1: `module` | missed 1 of 1: `mô đua` | missed 1 of 1: `module` |
| `Model` | missed 1 of 1: `mua đồ` | missed 1 of 1, 0 after correction: `mô đồ` | missed 1 of 1: `mua đồ` |
| `nginx` | missed 1 of 1: `ngit` | missed 1 of 1: `enrique` | missed 1 of 1: `android` |
| `node_modules` | missed 1 of 1: `node module` | missed 1 of 1: `nốt modules` | missed 1 of 1: `node module` |
| `npm run build` | missed 1 of 1: `nmbrunbuild` | missed 1 of 1: `nmp run bill` | missed 1 of 1: `nmb run view` |
| `orders.csv` | missed 1 of 1: `order chấm csv` | missed 1 of 1: `order chấm sir vi` | missed 1 of 1: `order chấm csv` |
| `package.json` | missed 1 of 1: `có có có có có có có có có có có có có c…` | missed 1 of 1: `filebunkett chấm titan` | missed 1 of 1: `bucket chấm jason` |
| `Pipeline` | missed 1 of 1: `file lại` | missed 1 of 1: `khoai lang` | missed 1 of 1: `vai lai` |
| `production` | ok | missed 2 of 2: `grab touch`, `redirection` | missed 1 of 2: `robloxon` |
| `prompt` | missed 1 of 1: `rom` | missed 1 of 1: `rome` | missed 1 of 1: `rom` |
| `pull request` | missed 1 of 1: `volly web` | missed 1 of 1: `body web` | missed 1 of 1: `google web` |
| `React` | missed 1 of 1: `hãy subscribe cho kênh ghiền mì gõ để kh…` | missed 1 of 1: `người ác` | missed 1 of 1: `huyễn` |
| `Rebase` | missed 1 of 1: `rebate` | missed 1 of 1: `vì vậy nhắn` | missed 1 of 1: `replay` |
| `repo` | missed 1 of 1: `loan garibald` | missed 1 of 1: `loan các rái bô` | missed 1 of 1: `bible` |
| `rollback` | missed 1 of 1: `roibart` | missed 1 of 1: `roi bát` | missed 1 of 1: `loi bác` |
| `SQL` | missed 1 of 1: `siêu gần` | missed 1 of 1: `siêu buồn` | missed 1 of 1: `xuyên quần` |
| `Tailwind` | missed 1 of 1: `theo quyền` | missed 1 of 1: `theo quyền` | missed 1 of 1: `theo nguyên` |
| `type hint` | missed 1 of 1: `thai hiên` | missed 1 of 1: `thai hinh` | missed 1 of 1: `thay phiên` |
| `TypeScript` | missed 1 of 1: `stylesuite` | missed 1 of 1: `style suýt` | missed 1 of 1: `style switch` |
| `user` | missed 1 of 1: `vui sợ` | missed 1 of 1: `như sờ` | missed 1 of 1: `du sờ` |
| `utils.py` | missed 1 of 1: `ot chấm by` | missed 1 of 1: `oi thi chấm bài` | missed 1 of 1: `ut bài` |
| `vector database` | missed 1 of 1: `vector ra bay` | missed 1 of 1: `fax to la bay` | missed 1 of 1: `vector ra bay` |
| `.gitignore` | missed 1 of 1: `chấm getinnore` | missed 1 of 1: `chấm chít in nó` | ok |
| `agent` | missed 1 of 1: `ai trên` | missed 1 of 1: `ai trình hãy` | ok |
| `Dockerfile` | ok | missed 1 of 1: `rốt cô pha do` | missed 1 of 1: `doc file` |
| `endpoint` | ok | missed 1 of 1: `em voi` | missed 1 of 1: `emboy` |
| `fetch_profile` | ok | missed 1 of 1: `vét rô phai` | missed 1 of 1: `fetchprofile` |
| `get_user_data` | ok | missed 1 of 1: `ghét như sờ đa ta` | missed 1 of 1: `getdatasource` |
| `git stash` | missed 1 of 1: `git start` | missed 1 of 1: `github tức tả` | ok |
| `integration test` | missed 1 of 1: `interaction test` | ok | missed 1 of 1: `iteration test` |
| `JavaScript` | ok | missed 1 of 1: `java suýt` | missed 1 of 1: `cha vào switch` |
| `linter` | missed 1 of 1: `linker` | missed 1 of 1: `inter` | ok |
| `memory leak` | missed 1 of 1: `memorylist` | missed 1 of 1: `memre list` | ok |
| `OpenAPI` | ok | missed 1 of 1: `open api a` | missed 1 of 1: `oven abi` |
| `overfitting` | missed 1 of 1: `overtit` | missed 1 of 1: `overexuyên tinh` | ok |
| `pagination` | missed 1 of 1: `valination` | missed 1 of 1: `navigation` | ok |
| `pandas` | missed 1 of 1: `mandap` | missed 1 of 1: `mandat` | ok |
| `PostgreSQL` | ok | missed 1 of 1: `boscry seattle` | missed 1 of 1, 0 after correction: `postgre sql` |
| `props` | missed 1 of 1: `block` | missed 1 of 1: `brook` | ok |
| `query` | missed 1 of 1: `covery` | missed 1 of 1: `fa rì` | ok |
| `Refactor` | missed 1 of 1, 0 after correction: `ray factor` | ok | missed 1 of 1, 0 after correction: `rồi factor` |
| `stack trace` | missed 1 of 1: `startj` | missed 1 of 1: `status` | ok |
| `State` | ok | missed 1 of 1: `stay` | missed 1 of 1: `sao` |
| `timeout` | ok | missed 1 of 1, 0 after correction: `tham ao` | missed 1 of 1: `thả mao` |
| `tool` | ok | missed 1 of 1: `tun` | missed 1 of 1: `tour` |
| `code` | ok | missed 1 of 2: `walcott` | ok |
| `component` | ok | missed 1 of 1, 0 after correction: `komponên` | ok |
| `controller` | ok | missed 1 of 1: `quần cho lân` | ok |
| `CSS` | ok | missed 1 of 1: `cns` | ok |
| `Django` | ok | missed 1 of 1: `ngân di danh gô` | ok |
| `GET` | ok | missed 1 of 1: `gates` | ok |
| `import` | ok | missed 1 of 1: `em bót` | ok |
| `index` | ok | missed 1 of 1: `thi minh đắc` | ok |
| `layout` | ok | missed 1 of 1: `lay on` | ok |
| `loading` | ok | missed 1 of 1: `lót đinh` | ok |
| `localhost` | ok | missed 1 of 1: `lô cầu hốt` | ok |
| `middleware` | ok | missed 1 of 1: `y đồ que` | ok |
| `POST` | missed 1 of 1: `bot` | ok | ok |
| `pull` | ok | missed 1 of 1: `walcott` | ok |
| `Python` | ok | missed 1 of 1: `bảng bai hon` | ok |
| `request` | ok | missed 1 of 1: `resort` | ok |
| `SQLite` | ok | missed 1 of 1: `seattle lại` | ok |
| `staging` | ok | missed 1 of 1: `status` | ok |
| `token` | ok | missed 1 of 1: `tô kính` | ok |

### Term correction

Sound threshold 0.85.

| Model | Term recall change (points) | Changes made | Clips better / worse |
|---|---|---|---|
| whisper-large-v3-turbo | +1.7 [+0.0, +4.3] | 2 | 2 / 0 |
| phowhisper-medium | +2.5 [+0.0, +5.6] | 7 | 3 / 1 |
| qwen3-asr-1.7b | +5.0 [+0.9, +10.1] | 9 | 6 / 1 |

| Model | Term recall after | In glossary: before → after | WER change (points) | Terms fixed / broken | No-term clips made worse |
|---|---|---|---|---|---|
| whisper-large-v3-turbo | 40.5% [30.4%, 49.6%] | 37.3% [26.2%, 48.6%] → 40.0% [28.8%, 51.4%] | -0.2 [-0.6, +0.0] | 2 / 0 | 0 of 19 |
| phowhisper-medium | 14.9% [8.9%, 21.3%] | 6.7% [1.4%, 12.7%] → 10.7% [4.2%, 17.8%] | -0.3 [-1.1, +0.5] | 3 / 0 | 1 of 19 |
| qwen3-asr-1.7b | 44.6% [34.2%, 54.8%] | 36.0% [23.7%, 48.6%] → 44.0% [31.2%, 56.2%] | -0.9 [-2.0, +0.0] | 6 / 0 | 1 of 19 |

Changes in clips that got worse:

| Model | Sentence | Before | After | Rule |
|---|---|---|---|---|
| phowhisper-medium | 084 | `cơm mít` | `commit` | glossary |
| qwen3-asr-1.7b | 084 | `cơm mít` | `commit` | glossary |

### By speaker, before correction

| Model | Speaker | WER | Term recall |
|---|---|---|---|
| whisper-large-v3-turbo | hei | 70.8% [17.2%, 175.3%] | 38.8% [28.7%, 48.4%] |
| phowhisper-medium | hei | 28.4% [23.6%, 33.3%] | 12.4% [6.7%, 18.8%] |
| qwen3-asr-1.7b | hei | 18.0% [14.1%, 21.7%] | 39.7% [29.9%, 50.0%] |

### Memory and speed

One clip at a time, greedy decoding.

| Model | Licence | Device | Peak VRAM | Median time per clip | × real time |
|---|---|---|---|---|---|
| whisper-large-v3-turbo | MIT | NVIDIA GeForce RTX 4060 Laptop GPU | 1.85 GB | 210 ms | 18.2 |
| phowhisper-medium | BSD-3-Clause | NVIDIA GeForce RTX 4060 Laptop GPU | 1.74 GB | 502 ms | 8.7 |
| qwen3-asr-1.7b | Apache-2.0 | NVIDIA GeForce RTX 4060 Laptop GPU | 4.25 GB | 544 ms | 7.8 |

### Second run: hei-louder

| Model | Run | WER | Term recall | Change after correction (points) |
|---|---|---|---|---|
| whisper-large-v3-turbo | main run | 70.8% [17.2%, 175.3%] | 38.8% [28.7%, 48.4%] | +1.7 [+0.0, +4.3] |
| whisper-large-v3-turbo | hei-louder | 19.9% [16.7%, 23.5%] | 40.5% [30.3%, 50.8%] | +1.7 [+0.0, +4.3] |
| phowhisper-medium | main run | 28.4% [23.6%, 33.3%] | 12.4% [6.7%, 18.8%] | +2.5 [+0.0, +5.6] |
| phowhisper-medium | hei-louder | 28.5% [23.6%, 33.6%] | 13.2% [7.5%, 19.6%] | +3.3 [+0.8, +6.9] |
| qwen3-asr-1.7b | main run | 18.0% [14.1%, 21.7%] | 39.7% [29.9%, 50.0%] | +5.0 [+0.9, +10.1] |
| qwen3-asr-1.7b | hei-louder | 17.6% [14.0%, 21.6%] | 38.0% [28.3%, 48.1%] | +4.1 [+0.8, +8.9] |

<!-- results:end -->

### Checks added after seeing the results

These were not planned, so they only help to read the main numbers and do not replace them.

- **Runaway output.** One endless repetition can dominate WER, so WER is also shown without it.
- **Quiet recording.** The author's clips were quiet (speech near -35 dB of full scale, about 15 dB above
  the background). `hei-louder` is the same recordings raised to a normal level with
  [louder.py](../scripts/louder.py).
- **Groups by number of letters, kinds of error, and terms missed by every model** were added to test the
  explanations in section 5.
- **Four sentences were recorded again.** In 029, 047, 079 and 097 all three models had agreed on words
  that differ from the script, so the author recorded these four again before the run shown here. This was
  decided after seeing transcripts, because of ordinary Vietnamese words and not because of missed terms.
  Whisper and Qwen each found one term fewer than in the first run, PhoWhisper the same number, and no
  answer under the rules in section 1 changed. In 047 all three models still write "21" for "20 mục", so
  that error is counted.

## 5. Failures and answer

*Drafted with an AI assistant (Claude) from the tables above and approved by the author on 2026-12-30. The
possible causes come from the author. All of it describes one speaker.*

### Answer

- **Which terms go wrong?** Most of them. The best models found about 40% of the terms, PhoWhisper 12%.
  Every model missed 57 of the 121, including everyday ones such as `commit`, `bug`, `push`, `null` and
  `pull request`.
- **Does the glossary correction help?** For Qwen3-ASR, yes under the rule in section 1: +5.0 points, with an
  interval just above zero, so the evidence is weak. For Whisper and PhoWhisper it is not shown.
- **Is it harmless?** No. No correct term was broken, but in two models it turned `cơm mít` (rice,
  jackfruit) into `commit`, and it changed 6 of 1,978 ordinary sentences.

### Why terms go wrong

The author suggested three causes.

| Possible cause | What the data says |
|---|---|
| The term sounds like Vietnamese | **Partly supported.** Only possible Vietnamese syllables were written for 65 of PhoWhisper's 106 misses, 34 of Qwen's 73 and 17 of Whisper's 74. Whisper more often wrote another English-looking word |
| The term is short | **Not supported.** Terms of up to 4 letters were found more often than terms of 8 or more, in all three models. Long terms include file names and terms of several words, so length itself may not be the reason |
| The speaker's pronunciation | **Cannot be tested with one speaker.** It needs more people reading the same sentences |

Some errors are easy to notice, such as `dark mode` written as `đốt mẫu`. Others look like a valid request:
`modal` became `module`, `Rebase` became `replay`, and PhoWhisper wrote `navigation` for `pagination`. These
may be worse for a coding agent, because nothing looks wrong. This report does not measure that.

Whisper also failed in two ways that are not about terms. It repeated one word without end in sentence 022,
and in sentence 055 it wrote an invitation to subscribe to a YouTube channel instead of what was said.

### Why the correction fixes so little

It fixed 6 of Qwen's 73 misses. Of the 67 that were left:

- 25 are terms that are not in the glossary;
- 26 are in the glossary, but the model wrote only possible Vietnamese syllables. The sound rule leaves
  those alone on purpose, to protect normal Vietnamese;
- 16 are in the glossary, but the text was not close enough to any term.

The `cơm mít` error comes from a form listed in the glossary. Sentence 084 was written as a trap for it.
Words separated by a comma are never joined, and Whisper kept the comma, so its text was safe. The other two
models left the comma out.

### What this suggests

- **Show corrections as suggestions that the user can undo. Do not apply them silently.** They help a little
  and are sometimes wrong. `correct()` already returns every change for this purpose.
- A correction that sees only the text cannot tell `cơm mít` from `commit`. The next thing to try is using
  the rest of the sentence, or giving the glossary to the recogniser itself. Neither was tested here.
- Any change to the glossary or the rules needs new recordings for its test.

## 6. Limits

- **One speaker first.** The results will describe one voice, one microphone and one room. The intervals
  will cover the choice of sentences, not other people.
- **Read speech.** Real dictation has pauses and restarts, so it is probably harder.
- **Small test.** Only 19 sentences have no English term. Even where a model shows no harm on them, the true
  rate could be up to about 15% (95% confidence).
- **The glossary fits this vocabulary.** Terms inside and outside the glossary are shown separately.
- **Recall ignores position.** A term counts if it appears anywhere in the output. "Written instead"
  comes from an approximate alignment.
- **Test errors must not feed the glossary.** If missed terms from section 4 are added to it, the same
  recordings can no longer be used as a test. New recordings are needed.
- **A right transcript is not a right action.** Whether the agent then does the right thing is a later
  study.

## 7. Repeat it

```bash
python3 -m devspeech record --speaker s01
.venv/bin/python -m devspeech run --out results/first
python3 -m devspeech paper results/first
```

For the louder copy: `scripts/louder.py`, a second `run --audio louder`, then `paper` with `--second`.

The harm file came from `python3 -m devspeech harm fleurs.txt --out examples/harm-fleurs.json`, with one
distinct sentence per line. Recordings and transcripts of a person stay on the author's computer until
that person agrees to share them, so until then others can repeat the method but not check these numbers.
