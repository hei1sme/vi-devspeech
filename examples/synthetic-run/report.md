# Results

> **Synthetic speech. This only shows that the pipeline runs.**
> It does not say how well any model understands people.

> Only 2 speakers. Intervals over so few speakers are rough.

Test split only. 95% bootstrap intervals over speakers and sentences.

## Models

| Model | WER | Term recall | Term recall, spaces ignored | WER, no-term sentences |
|---|---|---|---|---|
| whisper-large-v3-turbo | 10.9% [5.3%, 18.1%] | 70.3% [50.0%, 86.5%] | 73.4% [51.7%, 90.6%] | 3.2% [0.0%, 8.2%] |
| phowhisper-medium | 19.6% [11.2%, 27.9%] | 35.9% [18.2%, 54.8%] | 37.5% [19.4%, 56.5%] | 4.3% [0.0%, 13.3%] |
| qwen3-asr-1.7b | 8.2% [2.3%, 17.1%] | 76.6% [51.5%, 96.6%] | 81.2% [57.9%, 100.0%] | 2.1% [0.0%, 6.7%] |

## Term correction

Sound threshold 0.85.

| Model | Term recall after | In glossary: before → after | WER change (points) | Terms fixed / broken | No-term clips made worse |
|---|---|---|---|---|---|
| whisper-large-v3-turbo | 73.4% [53.3%, 89.7%] | 71.7% [50.0%, 91.7%] → 76.1% [52.9%, 95.0%] | -1.1 [-3.5, +0.0] | 2 / 0 | 0 of 8 |
| phowhisper-medium | 46.9% [25.0%, 66.7%] | 34.8% [13.6%, 57.7%] → 50.0% [22.7%, 72.9%] | -3.1 [-7.1, -0.2] | 7 / 0 | 0 of 8 |
| qwen3-asr-1.7b | 81.2% [57.7%, 96.9%] | 76.1% [45.5%, 100.0%] → 82.6% [55.0%, 100.0%] | -0.9 [-2.7, +0.0] | 3 / 0 | 0 of 8 |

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
