import os
from pathlib import Path
import signal
import subprocess
import sys
import unittest
from unittest.mock import patch

import restart_local as restart


class LocalRestart(unittest.TestCase):
    def test_existing_launch_formats(self):
        for script, command in (
            (restart.MCP, "node server.js"),
            (restart.MCP, f"{sys.executable.rsplit('/',1)[0]}/node ./server.js"),
            (restart.PREVIEW, ".venv/bin/python preview.py"),
            (restart.PREVIEW, f"{sys.executable} {restart.PREVIEW}"),
        ):
            with self.subTest(command=command), patch.object(Path, "is_file", return_value=True):
                self.assertTrue(restart.matches(command, script.parent, script))

    def test_unrelated_launches_are_rejected(self):
        for command, cwd in (
            ("node server.js", Path("/tmp/other-project")),
            ("node other.js", restart.MCP.parent),
            ("node another.js server.js", restart.MCP.parent),
            ("node server.js --stdio", restart.MCP.parent),
            ("python server.js", restart.MCP.parent),
        ):
            self.assertFalse(restart.matches(command, cwd, restart.MCP))

    def test_unknown_listener_is_left_running(self):
        with patch.object(restart, "listener", return_value=42), patch.object(
            restart, "inspect", side_effect=["p42\nfcwd\nn/tmp/other-project", "node server.js"]
        ), patch.object(os, "kill") as send:
            with self.assertRaisesRegex(RuntimeError, "left running"):
                restart.release(8792, restart.MCP)
            send.assert_not_called()

    def test_listener_that_changes_before_the_signal(self):
        with patch.object(restart, "listener", side_effect=[42, 43]), patch.object(
            restart, "inspect", side_effect=["p42\nfcwd\nn/tmp", "node server.js"]
        ), patch.object(os, "kill") as send:
            restart.release(8792, restart.MCP)
            send.assert_not_called()

    def test_release_waits_for_the_previous_process(self):
        for script, port, expected in ((restart.MCP, 8792, signal.SIGTERM),
                                       (restart.PREVIEW, 8000, signal.SIGINT)):
            # Use a disposable child. Only OS listener discovery is simulated.
            with self.subTest(script=script), subprocess.Popen(["sleep", "60"]) as child:
                try:
                    def listener(_port):
                        return child.pid if child.poll() is None else None
                    command = "node server.js" if script == restart.MCP else "python preview.py"
                    def inspect(program, *args):
                        return command if program == "ps" else f"p{child.pid}\nfcwd\nn{script.parent}"
                    with patch.object(restart, "listener", side_effect=listener), patch.object(restart, "inspect", side_effect=inspect):
                        restart.release(port, script)
                    self.assertEqual(child.wait(timeout=2), -expected)
                finally:
                    if child.poll() is None:
                        child.terminate()


if __name__ == "__main__":
    unittest.main()
