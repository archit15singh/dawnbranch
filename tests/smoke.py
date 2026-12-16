"""Exercise both skill entry points with disposable inputs and local remotes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from compression import zstd

SCRIPTS = Path(__file__).resolve().parents[1] / ".agents/skills/overnight/scripts"


class PilotTests(unittest.TestCase):
    def test_mining(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sessions = root / "sessions"
            sessions.mkdir()
            codex = root / "codex"
            codex.write_text('#!/bin/sh\ntouch "$CODEX_HOME/started"\nexit 1\n')
            codex.chmod(0o700)
            env = dict(os.environ, CODEX_HOME=tmp, PATH=tmp + os.pathsep + os.environ["PATH"])

            def run_miner():
                result = subprocess.check_output([sys.executable, SCRIPTS / "mine.py"], env=env)
                return json.loads(result)

            def turn(text):
                content = [{"type": "input_text", "text": text}]
                payload = dict(type="message", role="user", content=content)
                return json.dumps(dict(type="response_item", payload=payload))

            with zstd.open(sessions / "demo.jsonl.zst", "wt") as stream:
                print(turn("# AGENTS.md instructions"), file=stream)
                print(turn("Reply exactly READY"), file=stream)
                print(turn("Build a tiny offline reading list for engineering articles"), file=stream)

            initial = run_miner()
            self.assertEqual(initial["slots"], 0)
            self.assertEqual(initial["removed"], 2)
            self.assertEqual(len(initial["ideas"]), 1)
            self.assertIn("reading list", initial["ideas"][0]["text"])
            reset = int(time.time()) + 3600
            for weekly_used, expected in [(10, 3), (54, 1), (90, 0)]:
                limits = dict(primary=dict(used_percent=23, resets_at=reset),
                              secondary=dict(used_percent=weekly_used, resets_at=reset))
                (sessions / "usage.jsonl").write_text(json.dumps({"rate_limits": limits}))
                self.assertEqual(run_miner()["slots"], expected)
            self.assertFalse((root / "started").exists())

    def test_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", "-C", project, *args])
            git("init", "-q", "-b", "main")
            (project / "value").write_text("committed")
            git("add", "value")
            git("-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "Demo")
            (project / "value").write_text("uncommitted")
            original = git("rev-parse", "HEAD")
            command = [SCRIPTS / "rehearse.sh", project, "sh", "-c"]
            result = subprocess.check_output(command + ['test "$(cat value)" = committed'])
            self.assertIn(b"PASS local push", result)
            failure = subprocess.run(command + ["exit 42"], capture_output=True)
            self.assertEqual(failure.returncode, 42)
            self.assertNotIn(b"PASS", failure.stdout)
            self.assertEqual(git("rev-parse", "HEAD"), original)
            self.assertEqual((project / "value").read_text(), "uncommitted")


if __name__ == "__main__":
    unittest.main()
