#!/usr/bin/env python3
"""TinyASR 语音输入守护进程（配合 plasma-keyboard 屏幕键盘）。

监听 127.0.0.1:17893：
  POST /start  开始录音（按住语音键时）
  POST /stop   停止录音并返回识别文本（松开语音键时）
  POST /cancel 取消录音
  GET  /health 健康检查

识别引擎使用常驻的 tinyasr_cli --server 子进程，模型只加载一次。
"""

from __future__ import annotations

import fcntl
import logging
import os
import select
import signal
import subprocess
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

os.umask(0o077)
HOME = Path.home()
MODEL_DIR = HOME / ".local/share/tinyasr"
ASR_BIN = HOME / ".local/bin/tinyasr_cli"
STATE_DIR = HOME / ".local/state/tinyasr-voice-osk"
RUNTIME_DIR = Path(os.environ["XDG_RUNTIME_DIR"]) / "tinyasr-voice-osk"

HOST = "127.0.0.1"
PORT = 17893
LANG = "zh"
THREADS = 6
BEAM = 4
MAX_RECORD_SECONDS = 30.0
MIN_RECORD_SECONDS = 0.20
ASR_TIMEOUT = 25.0

STATE_DIR.mkdir(parents=True, exist_ok=True)
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=str(STATE_DIR / "daemon.log"),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("tinyasr-voice-osk")


def _unlink(path: Path | None) -> None:
    if path is None:
        return
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        log.debug("unlink %s failed: %s", path, exc)


class AsrServer:
    """常驻 tinyasr_cli --server 子进程，串行处理识别请求。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[str] | None = None

    def _alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _stop_locked(self) -> None:
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.close()
        except OSError:
            pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                proc.kill()
                try:
                    proc.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    pass

    def _start_locked(self) -> None:
        if self._alive():
            return
        if not ASR_BIN.is_file():
            raise RuntimeError(f"找不到识别程序: {ASR_BIN}")
        if not (MODEL_DIR / "zh.tzf").is_file() or not (MODEL_DIR / "silero_vad.onnx").is_file():
            raise RuntimeError(f"模型文件不完整: {MODEL_DIR}")

        self._stop_locked()
        log.info("启动 tinyasr 常驻服务")
        self._proc = subprocess.Popen(
            [
                str(ASR_BIN),
                "--dir",
                str(MODEL_DIR),
                "--lang",
                LANG,
                "--beam",
                str(BEAM),
                "--threads",
                str(THREADS),
                "--server",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        ready = self._readline_locked(ASR_TIMEOUT)
        if ready != "READY":
            self._stop_locked()
            raise RuntimeError(f"识别服务启动失败: {ready!r}")

    def _readline_locked(self, timeout: float) -> str:
        proc = self._proc
        if proc is None or proc.stdout is None:
            raise RuntimeError("识别服务未运行")
        ready, _, _ = select.select([proc.stdout], [], [], timeout)
        if not ready:
            raise TimeoutError("识别服务响应超时")
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("识别服务已退出")
        return line.strip()

    def preload(self) -> None:
        try:
            with self._lock:
                self._start_locked()
        except Exception as exc:
            log.error("预加载识别服务失败: %s", exc)

    def transcribe(self, wav_path: Path) -> str:
        with self._lock:
            last_exc: Exception | None = None
            for attempt in range(2):
                try:
                    self._start_locked()
                    proc = self._proc
                    assert proc is not None and proc.stdin is not None
                    proc.stdin.write(str(wav_path) + "\n")
                    proc.stdin.flush()
                    reply = self._readline_locked(ASR_TIMEOUT)
                    if reply.startswith("OK "):
                        return reply[3:].strip()
                    if reply == "OK":
                        return ""
                    if reply.startswith("ERR "):
                        raise RuntimeError(reply[4:])
                    raise RuntimeError(f"识别服务返回异常: {reply!r}")
                except Exception as exc:
                    last_exc = exc
                    log.warning("识别失败（第 %d 次）: %s", attempt + 1, exc)
                    self._stop_locked()
            raise RuntimeError(str(last_exc) if last_exc else "识别失败")

    def close(self) -> None:
        with self._lock:
            self._stop_locked()


class Recorder:
    """一次按住只录一段音频；超时自动丢弃，避免麦克风常开。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._path: Path | None = None
        self._token = 0
        self._timer: threading.Timer | None = None
        self._warm_proc: subprocess.Popen[bytes] | None = None
        self._warm_path: Path | None = None
        self._warm_timer: threading.Timer | None = None

    def _stop_warm_locked(self) -> None:
        if self._warm_timer is not None:
            self._warm_timer.cancel()
            self._warm_timer = None
        proc = self._warm_proc
        path = self._warm_path
        self._warm_proc = None
        self._warm_path = None
        if proc is not None and proc.poll() is None:
            try:
                proc.send_signal(signal.SIGINT)
                proc.wait(timeout=0.8)
            except (subprocess.TimeoutExpired, ProcessLookupError):
                try:
                    proc.kill()
                    proc.wait(timeout=0.5)
                except Exception:
                    pass
        _unlink(path)

    def _finish_warm(self, token: int) -> None:
        with self._lock:
            if token == self._token:
                self._stop_warm_locked()

    def prewarm(self, duration: float = 0.35) -> None:
        """短暂打开采集流以唤醒挂起的麦克风节点，随后丢弃音频。"""
        with self._lock:
            if self._proc is not None:
                return
            self._stop_warm_locked()
            self._token += 1
            token = self._token
            path = RUNTIME_DIR / f"warm-{os.getpid()}-{token}.wav"
            _unlink(path)
            self._warm_proc = subprocess.Popen(
                [
                    "parecord",
                    "--rate=16000",
                    "--channels=1",
                    "--format=s16le",
                    "--file-format=wav",
                    "--latency-msec=40",
                    str(path),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._warm_path = path
            self._warm_timer = threading.Timer(duration, self._finish_warm, args=(token,))
            self._warm_timer.daemon = True
            self._warm_timer.start()

    def _cancel_timer_locked(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _stop_proc_locked(self) -> Path | None:
        self._cancel_timer_locked()
        proc = self._proc
        path = self._path
        self._proc = None
        self._path = None
        if proc is None:
            return None
        if proc.poll() is None:
            try:
                proc.send_signal(signal.SIGINT)
                proc.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    try:
                        proc.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        pass
            except ProcessLookupError:
                pass
        return path

    def _timeout(self, token: int) -> None:
        with self._lock:
            if token != self._token or self._proc is None:
                return
            log.warning("录音超过 %.0f 秒，自动丢弃", MAX_RECORD_SECONDS)
            path = self._stop_proc_locked()
            _unlink(path)

    def start(self) -> None:
        with self._lock:
            self._stop_warm_locked()
            old = self._stop_proc_locked()
            _unlink(old)
            self._token += 1
            token = self._token
            path = RUNTIME_DIR / f"rec-{os.getpid()}-{token}.wav"
            _unlink(path)
            log.info("开始录音")
            self._proc = subprocess.Popen(
                [
                    "parecord",
                    "--rate=16000",
                    "--channels=1",
                    "--format=s16le",
                    "--file-format=wav",
                    "--latency-msec=40",
                    str(path),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._path = path
            self._timer = threading.Timer(MAX_RECORD_SECONDS, self._timeout, args=(token,))
            self._timer.daemon = True
            self._timer.start()

    def stop(self) -> Path | None:
        with self._lock:
            path = self._stop_proc_locked()
            if path is None:
                return None
            if not path.is_file() or path.stat().st_size <= 44:
                log.info("录音为空，忽略")
                _unlink(path)
                return None
            try:
                with wave.open(str(path), "rb") as wav:
                    frames = wav.getnframes()
                    rate = wav.getframerate() or 16000
                duration = frames / float(rate)
            except Exception as exc:
                log.warning("录音文件无效: %s", exc)
                _unlink(path)
                return None
            if duration < MIN_RECORD_SECONDS:
                log.info("录音过短（%.2f 秒），忽略", duration)
                _unlink(path)
                return None
            log.info("录音结束（%.2f 秒）", duration)
            return path

    def cancel(self) -> None:
        with self._lock:
            self._stop_warm_locked()
            path = self._stop_proc_locked()
            _unlink(path)


class VoiceApp:
    def __init__(self) -> None:
        self.recorder = Recorder()
        self.asr = AsrServer()

    def stop_and_transcribe(self) -> str:
        path = self.recorder.stop()
        # 极端情况下 /stop 比 /start 先到达处理线程，稍等一次。
        if path is None:
            time.sleep(0.12)
            path = self.recorder.stop()
        if path is None:
            return ""
        t0 = time.monotonic()
        try:
            text = self.asr.transcribe(path)
            log.info(
                "识别完成：%d 字，耗时 %.2f 秒",
                len(text),
                time.monotonic() - t0,
            )
            return text
        finally:
            _unlink(path)

    def close(self) -> None:
        self.recorder.cancel()
        self.asr.close()


APP = VoiceApp()


class Handler(BaseHTTPRequestHandler):
    server_version = "TinyASRVoiceOSK/1.0"

    def log_message(self, fmt: str, *args) -> None:  # 安静模式
        return

    def _reply(self, status: int, body: str = "") -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if data:
            self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self._reply(403)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/health":
            self._reply(200, "OK")
        else:
            self._reply(404, "not found")

    def do_POST(self) -> None:
        if (self.headers.get("Host") != f"{HOST}:{PORT}" or
                self.headers.get("X-Voice-Key") != "1" or
                self.headers.get("Origin") not in (None, "null")):
            self._reply(403)
            return
        path = urlparse(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length > 0:
                self.rfile.read(min(length, 65536))
        except Exception:
            pass

        try:
            if path == "/start":
                APP.recorder.start()
                self._reply(200, "RECORDING")
            elif path == "/prewarm":
                APP.asr.preload()
                self._reply(200, "WARM")
            elif path == "/stop":
                self._reply(200, APP.stop_and_transcribe())
            elif path == "/cancel":
                APP.recorder.cancel()
                self._reply(200, "CANCELLED")
            else:
                self._reply(404, "not found")
        except Exception as exc:
            log.exception("请求 %s 处理失败", path)
            self._reply(500, "request failed")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> int:
    # 单实例锁
    lock_path = RUNTIME_DIR / "daemon.lock"
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log.info("守护进程已在运行，退出新实例")
        return 0
    os.ftruncate(lock_fd, 0)
    os.write(lock_fd, str(os.getpid()).encode("ascii"))

    httpd = Server((HOST, PORT), Handler)
    stop_event = threading.Event()

    def handle_signal(signum, _frame) -> None:
        log.info("收到信号 %s，准备退出", signum)
        stop_event.set()

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    threading.Thread(target=APP.asr.preload, daemon=True).start()
    server_thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.25}, daemon=True)
    server_thread.start()
    log.info("守护进程已启动，监听 %s:%d (PID %d)", HOST, PORT, os.getpid())

    def cleanup() -> None:
        try:
            APP.close()
        finally:
            try:
                os.close(lock_fd)
            except OSError:
                pass
            _unlink(lock_path)

    try:
        while not stop_event.wait(0.5):
            pass
    finally:
        httpd.shutdown()
        httpd.server_close()
        cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
