import io
import json
import math
import struct
import threading
import urllib.error
import urllib.request
import wave

import pytest

from devspeech.data import load_clips, load_sentences
from devspeech.record import make_server


def tone(seconds=1.0, amplitude=8000, rate=16_000) -> bytes:
    samples = (int(amplitude * math.sin(i / 5)) for i in range(int(seconds * rate)))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"".join(struct.pack("<h", s) for s in samples))
    return buffer.getvalue()


@pytest.fixture
def page(tmp_path):
    server = make_server(load_sentences(), tmp_path / "s01", port=0)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def call(path, data=None, **headers):
        request = urllib.request.Request(base + path, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

    yield call, tmp_path
    server.shutdown()
    server.server_close()


def test_record_redo_and_progress(page):
    call, folder = page
    assert call("/api/clip/021", tone(1.0))[0] == 200
    assert call("/api/clip/021", tone(2.0))[0] == 200  # a second take replaces the first
    state = json.loads(call("/api/state")[1])
    assert [item["id"] for item in state["items"] if item["done"]] == ["021"]
    assert call("/api/clip/021")[1] == tone(2.0)
    [clip] = load_clips(folder)
    assert (clip.speaker, clip.kind, clip.split) == ("s01", "human", "test")


def test_page_is_served(page):
    call, _ = page
    assert b"<title>" in call("/")[1]


@pytest.mark.parametrize("data", [b"not audio", tone(0.1), tone(1.0, amplitude=0)])
def test_bad_audio_is_refused(page, data):
    call, folder = page
    assert call("/api/clip/021", data)[0] == 400
    assert not list(folder.glob("*/*.wav"))


def test_unknown_sentence_and_path_tricks_are_refused(page):
    call, _ = page
    assert call("/api/clip/999", tone())[0] == 404
    assert call("/api/clip/001", tone())[0] == 404  # a tuning sentence, and s01 is a test speaker
    assert call("/api/clip/..%2Fx", tone())[0] == 404


def test_other_websites_are_refused(page):
    call, _ = page
    assert call("/api/clip/021", tone(), Origin="https://example.com")[0] == 403
    assert call("/api/state", Host="example.com")[0] == 403
