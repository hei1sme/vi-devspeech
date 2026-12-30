# Synthetic run, 2026-12-30

**This is a pipeline test, not a benchmark result.** The voices are computer-made, and the authors of
the voice model describe its English as weak. Do not quote these scores as the quality of a model.

The transcripts and tables are in [examples/synthetic-run](../examples/synthetic-run/report.md).

## What was run

- 3 built-in voices of VieNeu-TTS v3 Nano. One voice read the 20 tuning sentences; two voices each
  read every 4th test sentence (20 sentences). 60 clips, 4.1 minutes of audio.
- 3 models on an RTX 4060 Laptop GPU (8 GB) under WSL2, one clip at a time.
- To repeat it: `scripts/synth.py` for the voice, then `devspeech run --audio synthetic`. The published
  run used `--every 4` for the test voices. Most clips were made before the script learned to add 0.3 s
  of silence at both ends, so the silence was added to those files afterwards.

## What it showed about the pipeline

- Every step runs, from text to report. Two runs of the models gave identical transcripts.
- All three models fit in 8 GB. The highest peak was 4.23 GB.
- **A laptop on battery ruins speed measurements.** The first run happened on battery: the GPU ran at 7%
  of its top clock and Whisper needed 6.9 s per clip instead of 0.25 s. The runner now records the clock,
  and the report warns about it. The speeds in the example were measured on mains power.
- The first word of a clip was often lost ("Viết" became "Tiết" or "thiết"). That may come from the
  voice model. Check whether it also happens with real recordings.

## Choosing the sound threshold

The default, 0.85, was set before any run. Two checks were then made, and neither uses test clips:

| Threshold | Word errors, tuning voice (3 models) | Changed lines in ordinary Vietnamese |
|---|---|---|
| 0.75 | 60 | 77 of 1,978 |
| 0.80 | 60 | 21 of 1,978 |
| **0.85** | **63** | **6 of 1,978** |
| 0.90 | 67 | 1 of 1,978 |

A lower threshold fixes a few more words but damages far more normal text, so 0.85 stays.

The ordinary text is every distinct Vietnamese transcript of
[FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0, revision `70bb2e8`), which is not
copied here. At 0.85, all changes hit foreign words and names: `Las` became `class`, `Ranch` became
`branch`, `Jon` became `join`. No Vietnamese word was changed. This is written text, not recogniser
output, so harm on real transcripts may differ.
