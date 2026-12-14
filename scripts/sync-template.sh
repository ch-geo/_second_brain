#!/usr/bin/env bash
# Copy the newest schema files from the template repo into this project. The script never commits.
#
# Usage: scripts/sync-template.sh [--dry-run] [--ref <branch>]
#
#   --dry-run      Fetch and show the diffstat, but change no files.
#   --ref <branch> The template branch to copy from (default: main).
#
# Steps:
#   1. Fetch the `template` remote (scripts/init.sh adds it).
#   2. Show a diffstat of the schema paths, from HEAD to template/<branch>.
#   3. Check out the schema paths from template/<branch>. Git stages the changes.
#   4. You review the changes with `git diff --staged`, and then commit them.
#
# Schema paths: CLAUDE.md, .claude/commands, .claude/hooks, _templates/wiki, scripts, .githooks, .github.
# The script never touches .claude/project.md, wiki/, raw/, "Progress Board.md" or scripts/ingest-skip.txt.
# It does not delete files: a file that the template removed stays in your repo.
set -euo pipefail

SCHEMA_PATHS="CLAUDE.md .claude/commands .claude/hooks _templates/wiki scripts .githooks .github"
DRY=0
BRANCH=main
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --ref)
      [ $# -ge 2 ] || { echo "error: --ref needs a branch name" >&2; exit 2; }
      BRANCH=$2
      shift ;;
    -h|--help) sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "error: unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
REF="template/$BRANCH"

if ! git remote get-url template >/dev/null 2>&1; then
  echo "error: no 'template' remote. Run scripts/init.sh, or run:" >&2
  echo "  git remote add template https://github.com/ch-geo/_second_brain.git" >&2
  exit 1
fi

echo "Fetching the template remote…"
git fetch --quiet template

if ! git rev-parse --verify --quiet "$REF^{commit}" >/dev/null; then
  echo "error: $REF does not exist after the fetch." >&2
  exit 1
fi

# Keep only the schema paths that exist in the template.
PATHS=()
for p in $SCHEMA_PATHS; do
  if git cat-file -e "$REF:$p" 2>/dev/null; then
    PATHS+=("$p")
  fi
done
if [ ${#PATHS[@]} -eq 0 ]; then
  echo "error: $REF has none of the schema paths." >&2
  exit 1
fi
# Project data inside a schema path: never copy it.
PATHS+=(":(exclude)scripts/ingest-skip.txt")

echo "Changes from HEAD to $REF in: $SCHEMA_PATHS"
if git diff --quiet HEAD "$REF" -- "${PATHS[@]}"; then
  echo "No changes. The schema matches $REF."
  exit 0
fi
git --no-pager diff --stat HEAD "$REF" -- "${PATHS[@]}"

if [ "$DRY" -eq 1 ]; then
  echo "[dry-run] would check out these paths from $REF. No files changed."
  exit 0
fi

# Stop if a schema path has uncommitted changes, so that the checkout cannot overwrite them.
if [ -n "$(git status --porcelain -- "${PATHS[@]}")" ]; then
  echo "error: these schema paths have uncommitted changes. Commit or stash them first:" >&2
  git status --short -- "${PATHS[@]}" >&2
  exit 1
fi

git checkout "$REF" -- "${PATHS[@]}"

echo
echo "Done. Git staged the template versions of the schema paths. Nothing is committed."
echo "Next:"
echo "  1. Review the changes: git diff --staged"
echo "  2. Undo a file that you want to keep as it was: git restore --staged --worktree --source=HEAD -- <file>"
echo "  3. Commit: git commit -m \"Sync the schema from the template\""
