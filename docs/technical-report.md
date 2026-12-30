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
   The models are told that the language is Vietnamese and get no hints about vocabulary.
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

**Not measured yet.** The pipeline was tested on [synthetic speech](synthetic-run.md) only. Those scores
are not results, and the command that fills this section refuses them.

<!-- results:end -->

## 5. Failures and answer

*To be written by the author after section 4 is filled.* It should cover:

- which groups of terms fail in every model, and which fail in only one;
- the kinds of error: another English word, Vietnamese syllables, a split or joined word, nothing at all;
- what the correction did not fix, and why: not in the glossary, too short, or stopped by the guard;
- every clip the correction made worse;
- the answer to the question for each model, using the rules in section 1.

## 6. Limits

- **One speaker first.** The results will describe one voice, one microphone and one room. The intervals
  will cover the choice of sentences, not other people.
- **Read speech.** Real dictation has pauses and restarts, so it is probably harder.
- **Small test.** With 19 sentences without terms, seeing no harm would still allow a true rate of up to
  about 15% (95% confidence).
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

The harm file came from `python3 -m devspeech harm fleurs.txt --out examples/harm-fleurs.json`, with one
distinct sentence per line. Recordings and transcripts of a person stay on the author's computer until
that person agrees to share them, so until then others can repeat the method but not check these numbers.
