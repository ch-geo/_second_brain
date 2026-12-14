#!/usr/bin/env bash
# Prepare a new project that you created from the template. Run it once, from the repo root.
#
# Usage: scripts/init.sh [--dry-run] [--template-maintainer] [collection-name]
#
#   --dry-run              Show the changes, but make none.
#   --template-maintainer  Allow a run in the template repo itself (origin = the template).
#   collection-name        Passed to scripts/setup-qmd.sh (default: slug of the folder name).
#
# Steps:
#   1. Stop if origin is the template repo. A project needs its own repo.
#   2. Stop if `git config user.name` is not set. /ingest uses it as the owner of TODO cards.
#   3. Set `core.hooksPath` to .githooks (secret check and wiki lint before each commit).
#   4. Reset wiki/log.md to its header and one `init` entry, if the log holds only template history.
#   5. Remove the template sample cards from Progress Board.md, if the wiki has no project content yet.
#   6. Add a `template` remote, for scripts/sync-template.sh.
#   7. Run scripts/setup-qmd.sh, if qmd is installed.
#
# The script is idempotent: a second run changes nothing that the first run already did.
set -euo pipefail

TEMPLATE_URL="https://github.com/ch-geo/_second_brain.git"

DRY=0
MAINTAINER=0
NAME=""
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --template-maintainer) MAINTAINER=1 ;;
    -h|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "error: unknown option: $arg" >&2; exit 2 ;;
    *) NAME="$arg" ;;
  esac
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '%s\n' "$*"; }
# do_or_say <description> <command…>: run the command, or only describe it in a dry run.
do_or_say() {
  local what=$1
  shift
  if [ "$DRY" -eq 1 ]; then
    say "[dry-run] would $what"
  else
    say "$what"
    "$@"
  fi
}

[ "$DRY" -eq 1 ] && say "Dry run: no changes."

# 1. origin must not be the template.
ORIGIN="$(git remote get-url origin 2>/dev/null || true)"
IS_TEMPLATE=0
case "$ORIGIN" in
  *[/:]ch-geo/_second_brain | *[/:]ch-geo/_second_brain.git | *[/:]ch-geo/_second_brain/) IS_TEMPLATE=1 ;;
esac
if [ "$IS_TEMPLATE" -eq 1 ]; then
  if [ "$MAINTAINER" -eq 1 ]; then
    say "origin is the template repo; continuing because of --template-maintainer."
  else
    cat >&2 <<EOF
error: origin points to the template repo ($ORIGIN).
A project needs its own repo. Do one of these:
  - On GitHub, click "Use this template" to create your repo, clone it, and run this script there.
  - Or create an empty repo, then point origin at it:
      git remote set-url origin <your-repo-url>
      git push -u origin main
To change the template repo itself, run: scripts/init.sh --template-maintainer
EOF
    exit 1
  fi
fi

# 2. git user.name is set.
if [ -z "$(git config user.name || true)" ]; then
  echo 'error: git user.name is not set. Run: git config --global user.name "<your name>"' >&2
  exit 1
fi
say "git user.name: $(git config user.name)"

# 3. Git hooks.
if [ "$(git config core.hooksPath || true)" = ".githooks" ]; then
  say "core.hooksPath is already .githooks."
else
  do_or_say "set core.hooksPath to .githooks" git config core.hooksPath .githooks
fi

# 4 and 5. Reset template history, but only in a wiki with no project content.
LOG="wiki/log.md"
BOARD="Progress Board.md"
has_project_content() {
  # Source pages or ingest entries mean that the project wiki has started.
  if ls wiki/sources/*.md >/dev/null 2>&1; then return 0; fi
  grep -Eq '^## \[[0-9-]+\] ingest \|' "$LOG"
}
ENTRIES="$(grep -c '^## \[' "$LOG" || true)"
if [ "$ENTRIES" = "1" ] && grep -Eq '^## \[[0-9-]+\] init \|' "$LOG"; then
  say "$LOG already has one init entry."
elif has_project_content; then
  say "$LOG has project history; left unchanged."
else
  TODAY="$(date +%Y-%m-%d)"
  reset_log() {
    # Keep the header (the lines before the first entry), then add one init entry.
    awk '/^## \[/ { exit } { print }' "$LOG" > "$LOG.tmp"
    printf '## [%s] init | Wiki scaffolded from template\n- Ran scripts/init.sh for a new project. The template history is in the template repo.\n' "$TODAY" >> "$LOG.tmp"
    mv "$LOG.tmp" "$LOG"
  }
  do_or_say "reset $LOG to its header and one init entry ($TODAY), removing $ENTRIES template entries" reset_log
fi

# Cards are "- [ ]" or "- [x]" lines (and their indented continuation lines) before the settings block.
CARDS="$(awk '/^%% kanban:settings/ { exit } /^- \[[ xX]\] / { n++ } END { print n + 0 }' "$BOARD")"
if [ "$CARDS" -eq 0 ]; then
  say "$BOARD has no cards."
elif has_project_content; then
  say "$BOARD has $CARDS cards, and the wiki has project content; left unchanged."
else
  clear_cards() {
    awk '
      /^%% kanban:settings/ { settings = 1 }
      settings { print; next }
      /^- \[[ xX]\] / { card = 1; next }
      card && /^[ \t]+[^ \t]/ { next }
      { card = 0; print }
    ' "$BOARD" > "$BOARD.tmp"
    mv "$BOARD.tmp" "$BOARD"
  }
  do_or_say "remove $CARDS template sample cards from $BOARD (lanes and settings stay)" clear_cards
fi

# 6. template remote.
CURRENT_TEMPLATE="$(git remote get-url template 2>/dev/null || true)"
if [ -z "$CURRENT_TEMPLATE" ]; then
  do_or_say "add the remote 'template' -> $TEMPLATE_URL" git remote add template "$TEMPLATE_URL"
elif [ "$CURRENT_TEMPLATE" = "$TEMPLATE_URL" ]; then
  say "Remote 'template' already points to $TEMPLATE_URL."
else
  say "warning: remote 'template' points to $CURRENT_TEMPLATE, not $TEMPLATE_URL. Left unchanged."
fi

# 7. qmd search index.
if command -v qmd >/dev/null 2>&1; then
  if [ -n "$NAME" ]; then
    do_or_say "run scripts/setup-qmd.sh $NAME" scripts/setup-qmd.sh "$NAME"
  else
    do_or_say "run scripts/setup-qmd.sh" scripts/setup-qmd.sh
  fi
else
  say "qmd not found: skipped scripts/setup-qmd.sh. Install qmd (npm i -g @tobilu/qmd), then run it."
fi

if [ "$DRY" -eq 1 ]; then
  say "Dry run done. Run without --dry-run to make these changes."
else
  say "Done. Review the changes with 'git status' and 'git diff', then commit them."
fi
