"""Release a Gomnium dev server's loopback listener before one bind retry."""
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
MCP = ROOT.parent / "docs-mcp-server" / "server.js"
PREVIEW = ROOT / "preview.py"


def inspect(*args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=4)
    if result.returncode:
        # lsof and ps return 1 with empty output when a process has exited.
        if result.returncode == 1 and not result.stderr.strip():
            return ""
        raise RuntimeError(f"Could not inspect the listener with {args[0]}.")
    return result.stdout.strip()


def listener(port):
    records = inspect("lsof", "-nP", "-a", "-u", str(os.getuid()),
                      f"-iTCP:{port}", "-sTCP:LISTEN", "-Fpn")
    if not records:
        return None
    pids = {int(row[1:]) for row in records.splitlines() if row.startswith("p")}
    addresses = {row[1:] for row in records.splitlines() if row.startswith("n")}
    if len(pids) != 1 or addresses != {f"127.0.0.1:{port}"}:
        raise RuntimeError(f"Port {port} has a different listener. It was left running.")
    return pids.pop()


def matches(command, cwd, script):
    # The supported launches have just two arguments. Match the entire command
    # so another Node or Python app with this script name as an argument is safe.
    for entry in (str(script), script.name, "./" + script.name):
        suffix = " " + entry
        if not command.endswith(suffix) or (cwd / entry).resolve() != script:
            continue
        executable = command[:-len(suffix)]
        name = Path(executable).name
        expected = r"node" if script == MCP else r"python(?:[23](?:\.\d+)?)?"
        if not re.fullmatch(expected, name, flags=re.IGNORECASE):
            continue
        if executable == name or (cwd / executable).is_file():
            return True
    return False


def verify(pid, script, port):
    cwd_lines = inspect("lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn").splitlines()
    directories = [Path(line[1:]) for line in cwd_lines if line.startswith("n")]
    command = inspect("ps", "-ww", "-p", str(pid), "-o", "command=")
    if listener(port) != pid:
        return False
    if len(directories) != 1 or not matches(command, directories[0], script):
        raise RuntimeError(f"Port {port} belongs to another process (PID {pid}). It was left running.")
    return True


def release(port, script):
    pid = listener(port)
    if pid is None or not verify(pid, script, port):
        return
    print(f"Restarting {script.parent.name} on port {port} (previous PID {pid})…",
          file=sys.stderr, flush=True)
    # Older preview versions handle Ctrl-C and join their build watcher. A
    # background preview can inherit an ignored SIGINT, so allow SIGTERM next.
    signals = [signal.SIGINT, signal.SIGTERM] if script == PREVIEW else [signal.SIGTERM]
    for sig in signals:
        if not verify(pid, script, port):
            return
        try:
            os.kill(pid, sig)
        except ProcessLookupError:
            return
        deadline = time.monotonic() + (12 if script == PREVIEW else 5)
        while time.monotonic() < deadline:
            if listener(port) != pid:
                return
            time.sleep(0.12)
    raise RuntimeError(f"The previous {script.parent.name} process (PID {pid}) still holds port {port}.")


if __name__ == "__main__":
    try:
        # Only the sibling Node project invokes this module as a subprocess.
        release(int(sys.argv[1]), MCP)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
