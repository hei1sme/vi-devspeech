# Related work: what exists and what is missing

Checked at the source on 2026-12-30: arXiv papers, Hugging Face dataset pages and GitHub READMEs.
Searches can miss things. If you know a dataset that belongs here, please open an issue.

## Short answer

Vietnamese speech with English programming words **does** exist in public data, inside larger sets
cut from online videos. We did not find a set that has all of these together:

- requests a developer dictates to a coding agent, not tutorials or lectures;
- references written by a person before recording, with every English term marked;
- written rules for numbers, file names and commands;
- speaker labels, so speakers can be kept apart between tuning and testing;
- recordings made with consent for this use.

That is the gap this repository works on.

## Closest speech data

| Source | What it is | Why it does not cover this |
|---|---|---|
| [g-group-ai-lab/vi-asr-tech-test](https://huggingface.co/datasets/g-group-ai-lab/vi-asr-tech-test) | **The closest one.** 508 real clips (0.49 h): software tutorials, programming, gadgets. CC BY-NC 4.0 | Explaining, not requesting. No term marks and no speaker field. Some references misspell the English word (`gaufana`, `sekiry group`, `docker combo`), so they cannot serve as exact spelling targets |
| [nhatminh/code_switch_OM](https://huggingface.co/datasets/nhatminh/code_switch_OM), [ViEn-CS-Enhanced](https://huggingface.co/datasets/azan100an/ViEn-CS-Enhanced) | About 49,700 clips cut from YouTube, with English words marked | All topics. The cards say that the labels were made by machine and not checked by people, and no licence for the audio is given |
| [TuanPhat/ViEn-CS-Speech](https://huggingface.co/datasets/TuanPhat/ViEn-CS-Speech) | 17 hours, general and technical words | Partly AI-generated speech, research-only, mixed source rights |
| [DongLaoAudio-Vi-En-2000h](https://huggingface.co/datasets/DongLao/DongLaoAudio-Vi-En-2000h) | 2,009 hours, 4,690 voices, CC BY 4.0 | Fully synthetic |
| [ViEn-CS](https://github.com/MyGit197/ViEn-CS) | 402 hours from public media, 17 topics, 142 hours with English words. Its two code-switching test sets (13 hours) were checked by people, and one is built from rare terms | General media speech, not dictated requests. The README does not list the topics or mention speaker labels. We read the README only, not the Kaggle files |
| [VietPrism](https://arxiv.org/abs/2609.30005) | 993 hours from online videos, 1,262 verified speakers, nearly half with English words | Speaker labels, but general video speech made for speech and deepfake research. We read the abstract only and did not find a download |
| [ViMedCSS](https://arxiv.org/abs/2602.12911) | 34 hours, 16,576 utterances, English medical terms | Medicine. Its lexicon-based term scoring is a useful model |
| [gijs/sea_speech](https://huggingface.co/datasets/gijs/sea_speech) | 473 hours of code-switched clips, Vietnamese included | Access is restricted, so we only read the summary |

## Closest benchmarks

| Source | Vietnamese | Task |
|---|---|---|
| [mu-bench](https://arxiv.org/abs/2609.32082) | Yes | Transcription of calls to a banking agent. It also explains why plain word error rate misleads |
| [Audio2Tool](https://arxiv.org/abs/2604.22821) | No mention; the dataset is tagged English | Speech to tool call: car, home, wearables |
| [SFC-Bench](https://arxiv.org/abs/2608.05126) | No mention in the paper | Speech to function call, built from existing dialogue data |

None of the three covers programming requests.

## Closest tools

- [eggcorn](https://github.com/innocomvn/eggcorn) (Apache-2.0) already measures term recall and learns
  correction rules from human edits, with Vietnamese office and meeting words. It needs transcripts
  you bring yourself. **If you want to learn corrections from your own edits, use it.** Our correction
  step is a smaller baseline whose main job is to be measured, above all for harm.
- [Vietnamese-English-CodeSwitching-ASR](https://github.com/UncleTien/Vietnamese-English-CodeSwitching-ASR)
  studies keyword biasing inside the recogniser, on medical data, and also reports false insertions.
- Dictation apps such as `haynoi`, `voinoi`, `spark` and Handy are possible users of this work, not
  competitors. This repository does not include an app.
