"""Bounded command execution with machine-readable progress and heartbeat."""
import json
import os
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from contextvars import ContextVar

_timeout = ContextVar("command_timeout", default=1800)
_heartbeat = ContextVar("heartbeat", default=5)

class CommandTimeout(RuntimeError):
    pass

class RenderPaused(RuntimeError):
    pass

def emit(event, **fields):
    print("STUDIO_EVENT " + json.dumps({"event": event, **fields}, ensure_ascii=False), file=sys.stderr, flush=True)

@contextmanager
def policy(timeout=1800, heartbeat=5):
    if not 1 <= timeout <= 3600 or not 1 <= heartbeat <= 30:
        raise ValueError("command timeout/heartbeat outside policy")
    t = _timeout.set(timeout)
    h = _heartbeat.set(heartbeat)
    try:
        yield
    finally:
        _timeout.reset(t)
        _heartbeat.reset(h)

def _stop(process):
    if process.poll() is None:
        if os.name == "posix":
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            process.kill()
    process.communicate()

def _progress(stderr):
    result = {}
    for line in (stderr or b"").decode(errors="replace").splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k in ("frame", "out_time_us", "speed") and len(v) <= 30:
            result[k] = v.strip()
    return result

def _phonetic_progress(stderr, seen):
    # communicate() returns cumulative output after timeouts: forward each complete
    # validated progress event once, never arbitrary subprocess diagnostics.
    for line in (stderr or b"").splitlines():
        if not line.startswith(b"STUDIO_EVENT "):continue
        try:obj=json.loads(line[len(b"STUDIO_EVENT "):])
        except (ValueError,UnicodeError):continue
        if not isinstance(obj,dict) or obj.get("event")!="phonetic_progress":continue
        done,total,reused=(obj.get(k) for k in ("completed","total","reused"))
        if all(type(v) is int for v in (done,total,reused)) and 0<=reused<=done<=total<=30 and done>seen:
            emit("phonetic_progress",completed=done,total=total,reused=reused);seen=done
    return seen

def command(args, cwd=None, timeout=None, *, capture_stderr=False, forward_phonetic=False):
    args = [str(x) for x in args]
    program = os.path.basename(args[0])
    limit = min(timeout or _timeout.get(), _timeout.get())
    start = time.monotonic()
    seen=0
    process = subprocess.Popen(args, cwd=cwd, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               start_new_session=os.name == "posix")
    try:
        while True:
            elapsed = time.monotonic() - start
            if elapsed >= limit:
                raise CommandTimeout(f"{program} exceeded {limit}s")
            try:
                out, err = process.communicate(timeout=min(_heartbeat.get(), limit-elapsed))
                if forward_phonetic:seen=_phonetic_progress(err,seen)
                break
            except subprocess.TimeoutExpired as exc:
                if forward_phonetic:seen=_phonetic_progress(exc.stderr,seen)
                emit("heartbeat", command=program, elapsed=round(time.monotonic()-start,1),
                     **_progress(exc.stderr))
        if process.returncode:
            raise RuntimeError(f"{program} failed: {err.decode(errors='replace')[-1800:]}")
        return err if capture_stderr else out
    except BaseException:
        _stop(process)
        raise
