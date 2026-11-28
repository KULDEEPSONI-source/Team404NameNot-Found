import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


class ToolExecutionError(RuntimeError):
    """Raised when an installed security tool fails to complete a valid scan."""


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False
    cancelled: bool = False
    available: bool = True


def find_executable(name: str) -> Optional[str]:
    """Locate an executable on PATH or in the active Python venv Scripts/bin directory."""
    found = shutil.which(name)
    if found:
        return found

    python_dir = Path(sys.executable).resolve().parent
    candidates = [python_dir / name, python_dir / f"{name}.exe"]
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    return None


def run_safe_command(
    args: List[str],
    *,
    cwd: Optional[Path] = None,
    timeout_seconds: int = 60,
    cancel_event: Optional[threading.Event] = None,
) -> CommandResult:
    """
    Execute an external analysis tool strictly with an argument array (shell=False),
    draining stdout/stderr concurrently to avoid pipe deadlocks, with timeout & cancellation.
    """
    if not args:
        raise ValueError("Command argument list cannot be empty.")

    exe = find_executable(args[0])
    if not exe:
        return CommandResult(
            returncode=-1,
            stdout="",
            stderr=f"Executable '{args[0]}' not found.",
            available=False,
        )

    cmd = [exe, *args[1:]]
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
    )

    out_chunks: List[str] = []
    err_chunks: List[str] = []

    def _drain(pipe, target: List[str]) -> None:
        if not pipe:
            return
        try:
            target.append(pipe.read())
        finally:
            try:
                pipe.close()
            except OSError:
                pass

    t_out = threading.Thread(target=_drain, args=(proc.stdout, out_chunks), daemon=True)
    t_err = threading.Thread(target=_drain, args=(proc.stderr, err_chunks), daemon=True)
    t_out.start()
    t_err.start()

    deadline = time.monotonic() + timeout_seconds
    timed_out = False
    cancelled = False

    while proc.poll() is None:
        if cancel_event and cancel_event.is_set():
            cancelled = True
            proc.terminate()
            break
        if time.monotonic() >= deadline:
            timed_out = True
            proc.kill()
            break
        time.sleep(0.1)

    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=2)

    t_out.join(timeout=2)
    t_err.join(timeout=2)

    return CommandResult(
        returncode=proc.returncode if proc.returncode is not None else -1,
        stdout="".join(out_chunks),
        stderr="".join(err_chunks),
        timed_out=timed_out,
        cancelled=cancelled,
    )
