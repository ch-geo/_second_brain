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
# Schema paths: CLAUDE.md, .claude/commands, .claude/hooks, .claude/settings.json, _templates/wiki, scripts,
#   tests, .githooks, .github, .obsidian/core-plugins.json, .obsidian/backlink.json, Home.md, _bases.
#   The sync overwrites a core plugin that you turned on or off in your own vault, and your edits to Home.md.
# .gitignore: the script adds the template lines that your .gitignore does not have. It never removes a line.
# .claude/tags.md: the script copies the template's starter file only if you have none. It never overwrites yours.
# The script never touches .claude/project.md, wiki/, raw/, "Progress Board.md" or scripts/ingest-skip.txt.
# It does not delete files: a file that the template removed stays in your repo.
set -euo pipefail
ARGS=("$@")

SCHEMA_PATHS="CLAUDE.md .claude/commands .claude/hooks .claude/settings.json _templates/wiki scripts tests .githooks .github .obsidian/core-plugins.json .obsidian/backlink.json Home.md _bases"
DRY=0
BRANCH=main
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --ref)
      [ $# -ge 2 ] || { echo "error: --ref needs a branch name" >&2; exit 2; }
      BRANCH=$2
      shift ;;
    -h|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "error: unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

ROOT="${SYNC_TEMPLATE_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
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

# Run the template's version of this script when it differs, so that new schema paths and steps apply in this sync.
# Without this, a new schema path arrives only on the second sync.
if [ -z "${SYNC_TEMPLATE_REEXEC:-}" ] && git cat-file -e "$REF:scripts/sync-template.sh" 2>/dev/null \
  && ! git show "$REF:scripts/sync-template.sh" | cmp -s - "${BASH_SOURCE[0]}"; then
  NEW_SCRIPT=$(mktemp)
  git show "$REF:scripts/sync-template.sh" > "$NEW_SCRIPT"
  echo "The template has a newer sync-template.sh. Running it."
  SYNC_TEMPLATE_REEXEC="$NEW_SCRIPT" SYNC_TEMPLATE_ROOT="$ROOT" exec bash "$NEW_SCRIPT" ${ARGS[@]+"${ARGS[@]}"}
fi
[ -z "${SYNC_TEMPLATE_REEXEC:-}" ] || trap 'rm -f "$SYNC_TEMPLATE_REEXEC"' EXIT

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

# .gitignore: find the non-blank template lines that the local file does not have.
# Your own lines (for example a rule that ignores raw/) stay, because a checkout would drop them.
GITIGNORE_ADD=""
if git cat-file -e "$REF:.gitignore" 2>/dev/null; then
  LOCAL_IGNORE=$(mktemp)
  [ -f .gitignore ] && cp .gitignore "$LOCAL_IGNORE"
  GITIGNORE_ADD=$(git show "$REF:.gitignore" | grep -v '^[[:space:]]*$' | grep -vxF -f "$LOCAL_IGNORE" || true)
  rm -f "$LOCAL_IGNORE"
fi

# .claude/tags.md: the project's tag list. Copy the template's starter file only when there is none.
TAGS_NEW=0
if [ ! -e .claude/tags.md ] && git cat-file -e "$REF:.claude/tags.md" 2>/dev/null; then
  TAGS_NEW=1
fi

echo "Changes from HEAD to $REF in: $SCHEMA_PATHS"
SCHEMA_SAME=0
git diff --quiet HEAD "$REF" -- "${PATHS[@]}" && SCHEMA_SAME=1
if [ "$SCHEMA_SAME" -eq 1 ] && [ -z "$GITIGNORE_ADD" ] && [ "$TAGS_NEW" -eq 0 ]; then
  echo "No changes. The schema matches $REF."
  exit 0
fi
[ "$SCHEMA_SAME" -eq 1 ] || git --no-pager diff --stat HEAD "$REF" -- "${PATHS[@]}"
if [ -n "$GITIGNORE_ADD" ]; then
  echo ".gitignore: $(printf '%s\n' "$GITIGNORE_ADD" | wc -l | tr -d ' ') template line(s) to add:"
  printf '%s\n' "$GITIGNORE_ADD" | sed 's/^/  + /'
fi
[ "$TAGS_NEW" -eq 0 ] || echo ".claude/tags.md: missing, the starter file from $REF will be added."

if [ "$DRY" -eq 1 ]; then
  echo "[dry-run] would check out these paths from $REF, add the .gitignore lines and any missing .claude/tags.md. No files changed."
  exit 0
fi

# Stop if a schema path or .gitignore has uncommitted changes, so that the sync cannot overwrite them.
if [ -n "$(git status --porcelain -- "${PATHS[@]}" .gitignore)" ]; then
  echo "error: these paths have uncommitted changes. Commit or stash them first:" >&2
  git status --short -- "${PATHS[@]}" .gitignore >&2
  exit 1
fi

[ "$SCHEMA_SAME" -eq 1 ] || git checkout "$REF" -- "${PATHS[@]}"
if [ -n "$GITIGNORE_ADD" ]; then
  if [ -s .gitignore ] && [ -n "$(tail -c 1 .gitignore)" ]; then
    echo >> .gitignore  # The file does not end with a newline.
  fi
  printf '\n# Added by scripts/sync-template.sh from %s\n%s\n' "$REF" "$GITIGNORE_ADD" >> .gitignore
  git add .gitignore
fi
if [ "$TAGS_NEW" -eq 1 ]; then
  mkdir -p .claude
  git show "$REF:.claude/tags.md" > .claude/tags.md
  git add .claude/tags.md
fi

echo
echo "Done. Git staged the template versions of the schema paths. Nothing is committed."
echo "Next:"
echo "  1. Review the changes: git diff --staged"
echo "  2. Undo a file that you want to keep as it was: git restore --staged --worktree --source=HEAD -- <file>"
echo "  3. Run python3 scripts/wiki_lint.py. New lint rules can fail on existing pages (for example a missing aliases:)."
echo "     Run /lint in Claude Code to fix them. The pre-commit hook blocks a commit with lint errors."
echo "  4. Commit: git commit -m \"Sync the schema from the template\""
