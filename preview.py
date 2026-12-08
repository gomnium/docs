"""Build and preview documentation from local checkouts."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import errno
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from threading import Event, Thread

from mcp_catalog import git
from restart_local import PREVIEW, release

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
URL = "http://localhost:8000/"


def inputs(checkouts):
    paths = [ROOT / name for name in ("build.py", "mcp_catalog.py", "roadmap.py", "roadmap.json", "terminal.json")]
    paths.append(checkouts["gomnium"] / "internal/reports/coverage/public-summary.json")
    paths.append(checkouts["vue"] / "package.json")
    for directory in ("sites", "shared", "docs/public"):
        paths.extend(path for path in (ROOT / directory).rglob("*") if path.is_file())
    for name, checkout in checkouts.items():
        paths.append(checkout / "README.md")
        if name in ("vue", "plugin-monitor"):
            continue
        files = subprocess.check_output(
            ["git", "-C", checkout, "ls-files", "-z", "--cached", "--others", "--exclude-standard",
             "--", "docs", ":(glob)**/README.md", "README.md"]
        )
        paths.extend(checkout / os.fsdecode(name) for name in files.split(b"\0") if name)
    # A commit, tag or dirty/clean transition can change the indexed version
    # without touching a README. Rebuild the snapshot on those transitions too.
    signature = {}
    for repo in [ROOT, *checkouts.values()]:
        state = git(repo, "status", "--porcelain=v2", "--branch")
        lines = state.splitlines()
        head = next((line for line in lines if line.startswith("# branch.oid ")), "")
        dirty = any(not line.startswith("# ") for line in lines)
        signature[repo, "revision"] = (head, dirty, git(repo, "tag", "--points-at", "HEAD"))
    for path in paths:
        try:
            signature[path] = path.stat().st_mtime_ns
        except FileNotFoundError:
            pass
    return signature


def main():
    monitor = WORKSPACE / "plugin-administration"
    if not monitor.is_dir():
        monitor = WORKSPACE / "plugin-monitor"
    if not monitor.is_dir():
        monitor = next((p for p in sorted(WORKSPACE.glob("monitor-backup.*/monitor"))
                        if (p / "README.md").is_file()), monitor)
    checkouts = {name: WORKSPACE / name for name in ("gomnium", "gomlin", "skeleton", "vue")}
    checkouts["plugin-monitor"] = monitor
    for name, checkout in checkouts.items():
        if not (checkout / "README.md").is_file():
            raise SystemExit(f"Missing local docs source for {name}: {checkout}")

    with tempfile.TemporaryDirectory(prefix="gomnium-docs-") as work:
        sources = Path(work)
        for name, checkout in checkouts.items():
            (sources / name).symlink_to(checkout, target_is_directory=True)

        def build():
            print("[Docs] Building from local checkouts…", flush=True)
            result = subprocess.run([sys.executable, ROOT / "build.py", "--sources", sources, "--base-url", URL])
            if result.returncode:
                print("[Docs] Build failed. Save a source change to retry.", file=sys.stderr, flush=True)

        stop = Event()

        def watch():
            previous = inputs(checkouts)
            build()
            while not stop.wait(1):
                current = inputs(checkouts)
                if current != previous:
                    previous = current
                    build()

        handler = partial(SimpleHTTPRequestHandler, directory=ROOT / "site")
        address = ("127.0.0.1", 8000)
        try:
            try:
                server = ThreadingHTTPServer(address, handler)
            except OSError as error:
                if error.errno != errno.EADDRINUSE:
                    raise
                release(address[1], PREVIEW)
                server = ThreadingHTTPServer(address, handler)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            raise SystemExit(f"[Docs] Cannot listen on {URL} {error}") from None
        with server:
            watcher = Thread(target=watch, daemon=True)
            watcher.start()
            print(f"[Docs] {URL} · refresh your browser after a rebuild", flush=True)
            # Handle terminal and background restarts using the same cleanup.
            signal.signal(signal.SIGINT, signal.default_int_handler)
            signal.signal(signal.SIGTERM, signal.default_int_handler)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                stop.set()
                watcher.join()


if __name__ == "__main__":
    main()
