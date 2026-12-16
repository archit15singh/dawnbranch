# SleepyToken Pilot

A Codex skill that turns recent session history into a shortlist of projects and rehearses delivery in disposable Git repositories. [SleepyToken](https://github.com/erkamyaman/sleepytoken) ranks the ideas and reads quota from local logs. Codex applies the [overnight skill](.agents/skills/overnight/SKILL.md) to decide what is worth building.

## Try it

Use macOS or Linux with Python 3.14 or newer, Git, Bash and the Codex CLI. Install SleepyToken on PATH or point SLEEPYTOKEN_BIN to its native executable. To build the tested version with a current stable Rust toolchain, run

```sh
cargo install --locked --git https://github.com/erkamyaman/sleepytoken.git --rev f4c0dcf3f9e653d78781fb91a091b48e1ff981d5 sleepytoken
python3 tests/smoke.py -v
```

The smoke tests use synthetic sessions and temporary repositories. They need no model account or GitHub credentials.

Start Codex in this checkout and ask

> Use $overnight to mine my Codex sessions. Pick up to three projects that fit my quota. Check for existing repos, rehearse each locally and report what passed. Keep everything local.

The skill filters injected instructions and repeated tool probes before ranking. It groups duplicates, excludes private or paused work and distinguishes new projects from replays. For a new idea it creates a small demonstration and a behavior check. For an existing repo it can verify the committed snapshot.

## Inspect the candidates

```sh
umask 077
report=$(mktemp)
python3 .agents/skills/overnight/scripts/mine.py > "$report"
python3 -m json.tool "$report" | less
rm "$report"
```

The miner reads user turns from JSONL and Zstandard files modified in the past 21 days under CODEX_HOME/sessions (default ~/.codex/sessions). It prints up to 60 candidates. The report may contain private prompts and paths. Keep it local. Invoking the skill lets your Codex session process those candidates.

The quota estimate reserves 30 percentage points of the smallest available window and budgets 15 points per slot. At 77% remaining that gives three slots. Missing or blocked usage gives zero. A missing weekly reading leaves only the reported window. Actual cost depends on the work.

## Rehearse a committed project

```sh
.agents/skills/overnight/scripts/rehearse.sh /path/to/project python3 -m unittest discover -s tests
```

Use a trusted offline verifier that exits nonzero on failure. The script exports HEAD, compiles Python files, runs the verifier, pushes to a local bare repo and merges in a second checkout. It reruns verification before updating main, checks the resulting SHA and removes the temporary repositories. The verifier runs with your normal shell permissions. Use an absolute interpreter path for a project-specific virtual environment.

This exercises a fresh publication. Existing branch conflicts, hosted checks and GitHub permissions require a live run. For live delivery, explicitly specify the targets, owner, visibility and permitted actions in your request to Codex. The skill uses Git and the authenticated GitHub CLI to handle the PR and verify the merged result. Neither helper publishes to GitHub or installs a schedule.
