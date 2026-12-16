#!/bin/bash
# Rehearse the proposed branch from an exact local commit. No GitHub client.
set -euo pipefail
source_dir=$(cd "${1:?project directory}" && pwd -P)
shift
test "$#" -gt 0 || { echo "Supply a verification command" >&2; exit 2; }
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
export GIT_AUTHOR_NAME=Rehearsal GIT_AUTHOR_EMAIL=dry-run@example.invalid
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
revision=$(git -C "$source_dir" rev-parse HEAD)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
remote="$stage/origin.git"
echo "Source $source_dir $revision"
echo "Simulate GitHub creation with a local bare repo"
git init -q --bare -b main "$remote"
git init -q -b main "$stage/work"
cd "$stage/work"
git commit -qm "Initialize rehearsal" --allow-empty
git push -q "$remote" main
git switch -qc candidate
git -C "$source_dir" archive "$revision" | tar -xf -
git add -f .
git commit -qm "Rehearse $revision"
check() {
    python3 -m compileall -q -x '/\.git/' .
    "$@"
    git diff --exit-code HEAD --quiet
}
check "$@"
git push -q "$remote" candidate
git clone -q "$remote" "$stage/review"
cd "$stage/review"
test "$(git rev-parse origin/candidate)" = "$(git -C "$stage/work" rev-parse HEAD)"
git merge -q --no-ff -m "Merge verified candidate" origin/candidate
check "$@"
git push -q origin main
test "$(git rev-parse HEAD)" = "$(git --git-dir="$remote" rev-parse main)"
git merge-base --is-ancestor origin/candidate HEAD
echo "PASS local push, merge, verification and main readback $(git rev-parse HEAD)"
