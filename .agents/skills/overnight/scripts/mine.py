"""Pre-filter Codex user turns before SleepyToken chooses its first snippet."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from compression import zstd

bundled = Path(__file__).resolve().parents[4] / ".local" / "sleepytoken"
default_binary = str(bundled) if bundled.is_file() else "sleepytoken"
binary = shutil.which(os.environ.get("SLEEPYTOKEN_BIN", default_binary))
codex = shutil.which("codex")
if not binary or not codex:
    raise SystemExit("Set SLEEPYTOKEN_BIN to the executable and put codex on PATH")
sessions = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "sessions"
if not sessions.is_dir():
    raise SystemExit(f"No Codex sessions directory at {sessions}")

noise = re.compile(r"^(#*\s*AGENTS\.md instructions|<environment_context>|<INSTRUCTIONS>|"
                   r"<skill>|\[SCHEDULED TASK|<turn_aborted>|sync skill router|"
                   r"Base directory for this skill|<permissions instructions>|"
                   r"Reply (in plain text|only|exactly)|Capability inventory only|"
                   r"Use the calculator_test|Run the authorized public LinkedIn check|"
                   r"Always reply in hundred words|[0-9a-f-]{36}\s)", re.I)
cutoff = time.time() - 21 * 86400

def turns(path):
    opener = zstd.open if path.suffix == ".zst" else open
    with opener(path, "rb") as stream:
        for line in stream:
            if b'"user"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict) or event.get("type") != "response_item":
                continue
            payload = event.get("payload")
            if not isinstance(payload, dict) or payload.get("role") != "user":
                continue
            for part in payload.get("content") or []:
                if isinstance(part, dict) and part.get("type") == "input_text":
                    text = part.get("text")
                    if isinstance(text, str) and text.strip():
                        yield text.strip()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    (root / "codex").symlink_to(codex)
    env = dict(os.environ, PATH=str(root), SLEEPYTOKEN_HOME=str(root), CODEX_HOME=str(sessions.parent.resolve()))

    def sleepy(*args):
        return json.loads(subprocess.check_output([binary, *args], env=env))

    status = next(a for a in sleepy("status", "--json")["agents"] if a["name"] == "codex")
    windows = [status[k] for k in ("left_percent", "weekly_left_percent") if status[k] is not None]
    available = 0
    if windows and not status["blocked_until"] and all(0 <= n <= 100 for n in windows):
        available = max(0, min(windows) - 30)

    clean = root / "clean"
    clean.mkdir()
    removed = files = 0
    for path in sessions.rglob("*"):
        if path.suffix not in (".jsonl", ".zst") or "subagents" in path.parts:
            continue
        modified = path.stat().st_mtime
        if modified < cutoff:
            continue
        files += 1
        target = clean / f"{files}-{path.name}.jsonl"
        with target.open("w") as output:
            for text in turns(path):
                if noise.match(text):
                    removed += 1
                    continue
                content = [{"type": "input_text", "text": text}]
                payload = dict(type="message", role="user", content=content)
                print(json.dumps(dict(type="response_item", payload=payload)), file=output)
        os.utime(target, (modified, modified))

    def toml_path(path):
        return json.dumps(str(path), ensure_ascii=False)

    (root / "config.toml").write_text(
        f'[sources]\nonly=["codex"]\nrepos=[{toml_path(root / "empty")}]\n'
        f'[agents.codex]\nsessions=[{toml_path(clean)}]\n')
    ideas = sleepy("ideas", "--limit", "60", "--json")
    for idea in ideas:
        idea["locations"] = [Path(p).name.partition("-")[2].removesuffix(".jsonl") for p in idea["locations"]]
    print(json.dumps(dict(files=files, removed=removed, quota=status, headroom=available,
                          slots=min(3, int(available // 15)), ideas=ideas), indent=2))
