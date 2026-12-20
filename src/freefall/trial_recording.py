"""Private, bounded task footage. Capture timestamps use the session clock."""

from __future__ import annotations
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time

from .redact import redact

MIN_FREE = 5 * 1024**3


class TrialRecorder:
    def __init__(self, task_id, start_t, fps, *, root=None):
        root = Path(root or Path.home() / ".freefall" / "recordings")
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if shutil.disk_usage(root).free < MIN_FREE:
            raise OSError("insufficient free disk for recording")
        self.path = root / (time.strftime("%Y%m%d-%H%M%S") + "-" + str(task_id))
        self.path.mkdir(mode=0o700)
        self.start_t = start_t
        self.fps = max(1, min(30, float(fps)))
        self.events = self.path / "timeline.jsonl"
        self.q = queue.Queue(maxsize=60)
        self.lock = threading.Lock()
        self.closed = False
        self.dropped = 0
        self.failed = False
        self.ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
        if not Path(self.ffmpeg).is_file():
            raise OSError("ffmpeg missing")
        self.worker = threading.Thread(target=self._write, name="trial-recorder", daemon=True)
        self.worker.start()

    def event(self, kind, t, **fields):
        try:
            data = {"type": kind, "t": round(t, 6), "offset_s": round(t - self.start_t, 6), **fields}

            def clean(x):
                if isinstance(x, str):
                    return redact(x)
                if isinstance(x, list):
                    return [clean(v) for v in x]
                if isinstance(x, dict):
                    return {k: clean(v) for k, v in x.items()}
                return x

            with self.lock:
                fd = os.open(self.events, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600)
                with os.fdopen(fd, "a", encoding="utf-8") as f:
                    f.write(json.dumps(clean(data), default=str) + "\n")
        except Exception:
            pass  # recording must not break or delay the agent

    def frame(self, frame):
        if self.closed or self.failed:
            return
        try:
            self.q.put_nowait((frame.t, frame.seq, frame.jpeg, frame.width, frame.height))
        except queue.Full:
            self.dropped += 1

    def close(self):
        self.closed = True  # worker drains queued frames and finalizes without blocking the agent

    def _write(self):
        proc = None
        written = 0
        last_t = self.start_t
        try:
            err = self.path / "encoder.log"
            with err.open("wb") as error:
                while not self.closed or not self.q.empty():
                    try:
                        t, seq, jpeg, w, h = self.q.get(timeout=0.25)
                    except queue.Empty:
                        continue
                    last_t = t
                    if written % 60 == 0 and shutil.disk_usage(self.path).free < MIN_FREE:
                        raise OSError("disk reserve reached")
                    if proc is None:
                        # Keep a playable fragmented MP4, with fixed even canvas.
                        w, h = max(2, w // 2 * 2), max(2, h // 2 * 2)
                        proc = subprocess.Popen(
                            [
                                self.ffmpeg,
                                "-hide_banner",
                                "-loglevel",
                                "error",
                                "-probesize",
                                "32",
                                "-analyzeduration",
                                "0",
                                "-use_wallclock_as_timestamps",
                                "1",
                                "-f",
                                "image2pipe",
                                "-framerate",
                                str(self.fps),
                                "-vcodec",
                                "mjpeg",
                                "-i",
                                "pipe:0",
                                "-vf",
                                f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
                                "-fps_mode",
                                "vfr",
                                "-c:v",
                                "libx264",
                                "-preset",
                                "ultrafast",
                                "-crf",
                                "25",
                                "-g",
                                "12",
                                "-movflags",
                                "+frag_keyframe+empty_moov+default_base_moof",
                                "-an",
                                str(self.path / "capture.mp4"),
                            ],
                            stdin=subprocess.PIPE,
                            stderr=error,
                            stdout=subprocess.DEVNULL,
                        )
                    proc.stdin.write(jpeg)
                    proc.stdin.flush()
                    self.event("frame", t, seq=seq, video_frame=written)
                    written += 1
        except Exception as exc:
            self.failed = True
            self.event("recording_error", last_t, error=type(exc).__name__)
        finally:
            if proc:
                try:
                    proc.stdin.close()
                    code = proc.wait(timeout=15)
                except Exception:
                    proc.kill()
                    code = proc.wait()
                self.event("encoder_exit", last_t, returncode=code, written=written, dropped=self.dropped)
            else:
                self.event("encoder_exit", last_t, written=0, dropped=self.dropped)
