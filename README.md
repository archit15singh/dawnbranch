# Dawnbranch

**Turn unfinished ideas from your Codex sessions into projects you can test.**

Dawnbranch is a Codex skill that looks through recent conversations, picks up to three projects that fit your remaining quota, and rehearses a Git merge for each one. You get a short list of what Codex built, what already existed, and which checks passed.

Suppose you’ve asked three times for a reading list that scores only new articles. Dawnbranch groups those requests and looks for an existing repo. If it finds one, it can replay the committed code against a test that checks whether unchanged articles get scored twice. If the idea is new, Codex can build a small demo around that same test.

## Try a local merge in under a minute

With Git, Bash and Python 3.14+ on macOS or Linux, you can rehearse Dawnbranch’s own delivery test. This example uses temporary repositories and works without a Codex account or GitHub credentials.

```sh
git clone https://github.com/archit15singh/dawnbranch.git
cd dawnbranch
.agents/skills/overnight/scripts/rehearse.sh . python3 tests/smoke.py PilotTests.test_delivery -v
```

Look for `PASS local push, merge, verification and main readback` followed by a commit SHA. The script checks the candidate, pushes it to a disposable local remote, merges in a second checkout, and runs the check again. It verifies the remote’s `main` and removes the temporary repos.

## Pick projects from your sessions

Install the Codex CLI and [SleepyToken](https://github.com/erkamyaman/sleepytoken). Dawnbranch uses SleepyToken for idea ranking and quota readings. To build the revision used in CI, run this with a current stable Rust toolchain.

```sh
cargo install --locked --git https://github.com/erkamyaman/sleepytoken.git --rev f4c0dcf3f9e653d78781fb91a091b48e1ff981d5 sleepytoken
python3 tests/smoke.py -v
codex
```

If you already have the native SleepyToken executable, put it on your PATH or set `SLEEPYTOKEN_BIN` to its absolute path. The smoke tests use synthetic sessions.

From the repo root, give Codex this prompt.

> Use $overnight to pick up to three projects from my recent Codex sessions. Check for existing repos first. For each pick, explain why it made the cut, run one meaningful acceptance test before and after a local merge, and report what passed. Keep everything local.

### How the shortlist works

1. **Find ideas.** The [miner](.agents/skills/overnight/scripts/mine.py) reads user turns from JSONL and Zstandard session files modified in the last 21 days. It filters common injected instructions and tool probes before SleepyToken ranks up to 60 candidates.
2. **Estimate capacity.** Dawnbranch takes the lowest reported quota percentage, reserves 30 percentage points, and budgets 15 per project. At 77% remaining, that leaves 47 points for three projects. Missing or blocked usage yields zero slots. If weekly data is missing, the estimate uses the available window. Actual usage can vary.
3. **Choose a testable outcome.** The [overnight skill](.agents/skills/overnight/SKILL.md) guides Codex to combine related requests, skip private and paused work, check for existing implementations, and define a small deliverable with a verification command.

The miner reads `$CODEX_HOME/sessions` or `~/.codex/sessions` by default. Its output may contain private prompts and local paths. Running the skill gives your Codex session access to those candidates. To inspect just the ranked output locally, run this from the repo root.

```sh
python3 .agents/skills/overnight/scripts/mine.py | less
```

## Rehearse your own project

Pass the [rehearsal script](.agents/skills/overnight/scripts/rehearse.sh) a Git checkout and a trusted offline check that exits with a failure code if verification fails.

```sh
.agents/skills/overnight/scripts/rehearse.sh /path/to/project python3 -m unittest discover -s tests
```

The script exports committed `HEAD`, so uncommitted edits stay in your checkout. It compiles Python files and runs your check with your usual shell permissions. Use an absolute path for a virtual environment’s interpreter. For other languages, include the build step in your check.

## Publish a selected project

For a live run, tell Codex which project to deliver, who owns the target repo, its visibility, and whether to create the repo, push a branch, open a PR, or merge. The skill guides Codex through those steps with Git and the authenticated GitHub CLI. It checks the reviewed commit and verifies the result on `main`.

Local rehearsal covers a fresh repository. Existing branch conflicts, hosted CI and GitHub permissions are checked during live delivery. Dawnbranch runs on demand.
