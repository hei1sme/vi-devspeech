![vi-devspeech: the spoken word commit is written as comic, con mít and con bit](docs/cover.png)

# vi-devspeech

[![Tests](https://github.com/hei1sme/vi-devspeech/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/hei1sme/vi-devspeech/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-214CE8)
[![Code license: MIT](https://img.shields.io/badge/code-MIT-214CE8)](LICENSE)

Developers in Vietnam often dictate to coding agents in Vietnamese mixed with English:

> *"Gộp 3 **commit** cuối rồi tạo **pull request**, nhớ chạy lại **unit test**."*

Speech recognition tends to break exactly the English words, and those are the words the agent needs.
Overall word error rate hides this, because most of the sentence is still right.

The research question:

> **Which English terms do local speech models get wrong inside Vietnamese speech, and does correcting
> them with your own glossary help without harming other text?**

## First answer, from one speaker

80 test sentences with 121 English terms, read by the author:

| Model | English terms found | After correction | Word error rate |
|---|---|---|---|
| Qwen3-ASR-1.7B | 39.7% | 44.6% | 18.0% |
| Whisper large-v3-turbo | 38.8% | 40.5% | 70.8% (20.4% without one endless repetition) |
| PhoWhisper-medium | 12.4% | 14.9% | 28.4% |

Four sentences (029, 047, 079, 097) were recorded again after the author saw the model output, and the
table shows the run after that. The reason was ordinary Vietnamese words, not missed terms. Whisper and
Qwen each found one English term fewer than in the first run, and PhoWhisper found the same number; see
the [technical report](docs/technical-report.md).

- Every model missed 57 of the 121 terms, including `commit`, `bug` and `pull request`.
- Correction helped Qwen, with weak evidence. For the other two, a benefit is not shown.
- Correction is not harmless: in two models `cơm mít` (rice, jackfruit) became `commit`. Show it as a
  suggestion, do not apply it silently.

**This describes one voice reading from a script, not Vietnamese developers in general.** Intervals, every
missed term and the limits are in the [technical report](docs/technical-report.md). Its decision rules were
written before any human recording.

## What is here

- **a test set**: 100 written requests with every English term marked, and rules for numbers, file
  names and commands;
- **a comparison** of three speech models that run on one 8 GB laptop GPU;
- **a term-correction step** that uses your own glossary, tested for the damage it can do to normal
  Vietnamese.

It is not a dictation app. It is meant to be useful to people who build one.

## Status

**Version 0.1.** The results are preliminary.

| Part | State |
|---|---|
| Sentences, conventions, glossary | Written. Not yet reviewed by a second Vietnamese developer |
| Recording page, scoring, model runner, correction, tests | Working |
| Synthetic speech, to test the pipeline | Done, see [docs/synthetic-run.md](docs/synthetic-run.md). Not a benchmark result |
| Recordings | One speaker, 80 test sentences. The audio is private and not in this repository |
| [Technical report](docs/technical-report.md) | First version complete, one speaker |
| Volunteers | Blocked until the [consent form](docs/consent-vi.md) and [legal questions](docs/legal-notes.md) are reviewed |

## Quick start

Python 3.11 or newer. Checking, recording, scoring and correcting need **no packages at all**:

```bash
git clone https://github.com/hei1sme/vi-devspeech.git
cd vi-devspeech
python3 -m devspeech check
```

Score the example run that comes with the repository (synthetic voices):

```bash
python3 -m devspeech report examples/synthetic-run
```

Correct text from the command line:

```bash
echo "sửa com mít này rồi tạo pun ri quét" | python3 -m devspeech correct
```

### Record yourself

```bash
python3 -m devspeech record --speaker s01
```

Open <http://localhost:8931>. Press <kbd>Space</kbd> to start and stop, listen, then <kbd>Enter</kbd>
to save. You can stop and continue later. The audio stays in `recordings/`, which git ignores.
Use a code for the speaker, not a name. If another program answers at that address, add `--port 8947`
and open that port instead.

### Compare the models

This step needs about 9 GB of downloads for the models, plus PyTorch. A GPU is optional but much faster.

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[asr]"
.venv/bin/python -m devspeech run --out results/first
.venv/bin/python -m devspeech report results/first
```

`python3 -m devspeech paper results/first` puts the same tables into the technical report. It refuses
synthetic speech.

On Debian or Ubuntu, `python3 -m venv` may first need `sudo apt install python3-venv`.

To run the whole pipeline without recording anything, make synthetic speech first with
[scripts/synth.py](scripts/synth.py), then add `--audio synthetic`.

## Models

| Model | Licence | Why it is here |
|---|---|---|
| [whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo) | MIT | Common multilingual default |
| [PhoWhisper-medium](https://huggingface.co/vinai/PhoWhisper-medium) | BSD-3-Clause | Whisper fine-tuned for Vietnamese |
| [Qwen3-ASR-1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B-hf) | Apache-2.0 | Newer multilingual model that lists Vietnamese |

Versions are pinned in [devspeech/models.py](devspeech/models.py). The official PhoWhisper page needs a
login, so the runner uses a public copy and checks that the weights are byte-for-byte the same.

## Use the correction in your own app

```python
from pathlib import Path
from devspeech.correct import correct, load_glossary

glossary = load_glossary(Path("my-glossary.tsv"))  # term <tab> heard form | heard form
text, changes = correct("sửa com mít này", glossary)
```

`changes` lists every replacement with its position and the rule behind it, so your app can show it and
let the user undo it. To check a glossary for harm, run it on ordinary Vietnamese text, one sentence per
line: `python3 -m devspeech harm my-text.txt`.

## Limits

- **Read speech, not real dictation.** People hesitate and restart when they think aloud. These
  sentences are read from a screen, so real use is likely harder.
- **One speaker is one speaker.** The first results describe the author's voice only. Reports say
  so, and their intervals do not cover other people, accents or microphones.
- **80 test sentences are few.** Small differences between models will not be clear.
- **A right transcript is not a right action.** A later version could measure whether the agent does
  the right thing after hearing the request. That is planned, not built.
- The glossary was written for this vocabulary, so correction helps here more than it would with an
  unrelated glossary. Reports show listed and unlisted terms separately.

## More

- [What already exists, and what is missing](docs/related-work.md)
- [Technical report](docs/technical-report.md)
- [Conventions for text, scoring and splits](docs/conventions.md)
- [Consent form, draft, in Vietnamese](docs/consent-vi.md) and [legal notes](docs/legal-notes.md)

Run the tests with `pip install -e ".[dev]"` and `pytest`.

Code: [MIT](LICENSE). Sentences and glossary: [CC BY 4.0](data/LICENSE.md). Built by
[Le Nguyen Gia Hung](https://heiisme.me) with help from an AI coding assistant (Claude).
