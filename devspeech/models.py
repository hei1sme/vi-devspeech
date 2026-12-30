"""Run local speech recognition models one at a time and measure memory and speed."""

import gc
import hashlib
import os
import platform
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from devspeech.data import Clip, wav_seconds, write_jsonl

SAMPLE_RATE = 16_000


@dataclass(frozen=True)
class ModelSpec:
    name: str
    repo: str
    revision: str  # pinned, so a later upload cannot change the results
    family: str  # "whisper" or "qwen3"
    licence: str
    weights_sha256: str = ""


MODELS = {
    spec.name: spec
    for spec in (
        ModelSpec(
            name="whisper-large-v3-turbo",
            repo="openai/whisper-large-v3-turbo",
            revision="41f01f3fe87f28c78e2fbf8b568835947dd65ed9",
            family="whisper",
            licence="MIT",
        ),
        # vinai/PhoWhisper-medium asks for a Hugging Face login. This public copy has the same
        # weights file: its SHA-256 equals the one listed in the VinAI repository, and it is
        # checked again before loading. The licence is the original one, BSD-3-Clause.
        ModelSpec(
            name="phowhisper-medium",
            repo="huuquyet/PhoWhisper-medium",
            revision="59a7b55b21321923b1131618fccf6c3a2cb6fbd2",
            family="whisper",
            licence="BSD-3-Clause",
            weights_sha256="699b8650035692ceb72db1d24c2879654e1cf9fa2d422a3bb14ac990b5141c59",
        ),
        ModelSpec(
            name="qwen3-asr-1.7b",
            repo="Qwen/Qwen3-ASR-1.7B-hf",
            revision="bcd2b5b7f32b480ab5790554cfa8347f246a14f3",
            family="qwen3",
            licence="Apache-2.0",
        ),
    )
}


def read_audio(path: Path):
    """16-bit WAV of any rate -> mono float samples at 16 kHz."""
    import wave

    import numpy as np
    import soxr

    with wave.open(str(path)) as wav:
        if wav.getsampwidth() != 2:
            raise ValueError(f"{path}: expected 16-bit WAV")
        rate, channels = wav.getframerate(), wav.getnchannels()
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    samples = samples.reshape(-1, channels).mean(axis=1).astype("float32") / 32768
    return soxr.resample(samples, rate, SAMPLE_RATE) if rate != SAMPLE_RATE else samples


def _check_weights(spec: ModelSpec) -> None:
    from huggingface_hub import hf_hub_download

    path = hf_hub_download(spec.repo, "pytorch_model.bin", revision=spec.revision)
    with open(path, "rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if digest != spec.weights_sha256:
        raise RuntimeError(f"{spec.name}: the weights file does not match the expected SHA-256")


def _load(spec: ModelSpec, device: str):
    """Return a function: samples -> text."""
    import torch
    from transformers import AutoProcessor

    # For .bin weights, transformers otherwise asks a public web service to convert the model and
    # downloads the result in the background: extra traffic, and unpinned files.
    os.environ["DISABLE_SAFETENSORS_CONVERSION"] = "1"
    if spec.weights_sha256:
        _check_weights(spec)
    dtype = torch.float16 if device == "cuda" else torch.float32
    processor = AutoProcessor.from_pretrained(spec.repo, revision=spec.revision)
    options = {"revision": spec.revision, "dtype": dtype}

    if spec.family == "whisper":
        from transformers import WhisperForConditionalGeneration

        model = WhisperForConditionalGeneration.from_pretrained(spec.repo, **options)
        model.to(device).eval()

        def transcribe(samples) -> str:
            inputs = processor(
                samples,
                sampling_rate=SAMPLE_RATE,
                return_tensors="pt",
                return_attention_mask=True,
            ).to(device, dtype)
            ids = model.generate(
                **inputs, language="vi", task="transcribe", num_beams=1, do_sample=False
            )
            return processor.batch_decode(ids, skip_special_tokens=True)[0].strip()

        return transcribe

    from transformers import AutoModelForMultimodalLM

    options["dtype"] = torch.bfloat16 if device == "cuda" else torch.float32
    model = AutoModelForMultimodalLM.from_pretrained(spec.repo, **options).to(device).eval()

    def transcribe(samples) -> str:
        inputs = processor.apply_transcription_request(audio=samples, language="Vietnamese")
        inputs = inputs.to(model.device, model.dtype)
        ids = model.generate(**inputs, max_new_tokens=256, do_sample=False)
        ids = ids[:, inputs["input_ids"].shape[1] :]
        return processor.decode(ids, return_format="transcription_only")[0].strip()

    return transcribe


def _gpu_clock() -> float | None:
    """Current GPU clock as a share of its maximum. A laptop on battery can fall below 0.1."""
    query = ["nvidia-smi", "--query-gpu=clocks.sm,clocks.max.sm", "--format=csv,noheader,nounits"]
    try:
        output = subprocess.run(query, capture_output=True, text=True, timeout=10).stdout
        now, highest = output.splitlines()[0].split(",")
        return round(int(now) / int(highest), 2)
    except (OSError, subprocess.TimeoutExpired, IndexError, ValueError):
        return None


def run_model(spec: ModelSpec, clips: list[Clip], out: Path) -> dict:
    """Transcribe every clip one by one, as a dictation app would, and write one JSONL file."""
    import torch
    import transformers

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    transcribe = _load(spec, device)
    load_seconds = time.perf_counter() - started

    audio = [read_audio(clip.path) for clip in clips]
    with torch.inference_mode():
        transcribe(audio[0])  # the first call is slower, so it is not timed
        rows, latencies = [], []
        for clip, samples in zip(clips, audio, strict=True):
            started = time.perf_counter()
            text = transcribe(samples)
            latencies.append(time.perf_counter() - started)
            rows.append({"speaker": clip.speaker, "id": clip.sentence_id, "text": text})
    gpu_clock = _gpu_clock() if device == "cuda" else None  # while the GPU is still warm
    write_jsonl(out / f"{spec.name}.jsonl", rows)

    audio_seconds = sum(wav_seconds(clip.path) for clip in clips)
    info = {
        **asdict(spec),
        "device": torch.cuda.get_device_name() if device == "cuda" else platform.processor(),
        "peak_vram_gb": round(torch.cuda.max_memory_reserved() / 1e9, 2)
        if device == "cuda"
        else None,
        "load_seconds": round(load_seconds, 1),
        "audio_seconds": round(audio_seconds, 1),
        "compute_seconds": round(sum(latencies), 1),
        "times_real_time": round(audio_seconds / sum(latencies), 1),
        "median_latency_ms": round(sorted(latencies)[len(latencies) // 2] * 1000),
        "cpu_load": round(os.getloadavg()[0] / os.cpu_count(), 2),  # above 1: the PC was busy
        "gpu_clock": gpu_clock,
        "torch": torch.__version__,
        "transformers": transformers.__version__,
    }
    del transcribe, audio
    gc.collect()
    if device == "cuda":
        torch.cuda.empty_cache()
    return info
