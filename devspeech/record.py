"""A local web page for recording the sentences. Nothing leaves this computer."""

import io
import json
import os
import re
import wave
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from devspeech.data import Sentence, write_speaker

PAGE = Path(__file__).with_name("record.html")
MAX_BYTES = 20_000_000
CLIP_PATH = re.compile(r"/api/clip/(\w+)")


def check_wav(data: bytes) -> None:
    """Raise ValueError unless the data is a short mono 16-bit WAV with sound in it."""
    try:
        with wave.open(io.BytesIO(data)) as wav:
            width, channels = wav.getsampwidth(), wav.getnchannels()
            seconds = wav.getnframes() / wav.getframerate()
            frames = wav.readframes(wav.getnframes())
    except (wave.Error, EOFError, ZeroDivisionError) as error:
        raise ValueError("not a WAV file") from error
    if width != 2 or channels != 1:
        raise ValueError("expected mono 16-bit WAV")
    if not 0.5 <= seconds <= 60:
        raise ValueError(f"clip is {seconds:.1f} s long; expected 0.5 to 60 s")
    if not any(frames):
        raise ValueError("clip is silent; check the microphone")


def make_server(
    sentences: dict[str, Sentence], folder: Path, *, split: str = "test", port: int = 8765
) -> ThreadingHTTPServer:
    if not (folder / "speaker.json").exists():
        write_speaker(
            folder,
            kind="human",
            split=split,
            started=date.today().isoformat(),
            sharing="local only: no consent to share",
        )
    # A speaker reads only the sentences of their own split; the others would never be scored.
    split = json.loads((folder / "speaker.json").read_text(encoding="utf-8"))["split"]
    sentences = {id_: s for id_, s in sentences.items() if s.set == split}

    class Handler(BaseHTTPRequestHandler):
        def _reply(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, value: dict) -> None:
            self._reply(status, json.dumps(value, ensure_ascii=False).encode(), "application/json")

        def _is_local(self) -> bool:
            """Refuse requests that another website makes through the browser."""
            here = self.server.server_address[1]
            hosts = {f"localhost:{here}", f"127.0.0.1:{here}"}
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in hosts and (
                origin is None or origin in {f"http://{host}" for host in hosts}
            )

        def _clip(self) -> Path | None:
            match = CLIP_PATH.fullmatch(self.path.split("?")[0])
            return folder / f"{match[1]}.wav" if match and match[1] in sentences else None

        def do_GET(self) -> None:
            clip = self._clip()
            if not self._is_local():
                self._json(403, {"error": "local requests only"})
            elif self.path == "/":
                self._reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/state":
                items = [
                    {
                        "id": s.id,
                        "text": s.text,
                        "terms": [term.text for term in s.terms],
                        "say": s.say if s.say != s.text else "",
                        "done": (folder / f"{s.id}.wav").exists(),
                    }
                    for s in sentences.values()
                ]
                self._json(200, {"speaker": folder.name, "folder": str(folder), "items": items})
            elif clip and clip.exists():
                self._reply(200, clip.read_bytes(), "audio/wav")
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self) -> None:
            clip = self._clip()
            size = int(self.headers.get("Content-Length") or 0)
            if not self._is_local():
                self._json(403, {"error": "local requests only"})
            elif clip is None:
                self._json(404, {"error": "unknown sentence"})
            elif not 0 < size <= MAX_BYTES:
                self._json(413, {"error": "clip is empty or too large"})
            else:
                data = self.rfile.read(size)
                try:
                    check_wav(data)
                except ValueError as error:
                    self._json(400, {"error": str(error)})
                    return
                # Write next to the old take, then swap, so a crash cannot leave half a file.
                temporary = clip.with_suffix(".part")
                temporary.write_bytes(data)
                os.replace(temporary, clip)
                self._json(200, {"saved": clip.name})

        def log_message(self, *args) -> None:
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
