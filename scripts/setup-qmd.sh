#!/usr/bin/env bash
# Register this project's wiki/ as a qmd collection and fill the placeholders in .claude/project.md.
# Usage: scripts/setup-qmd.sh [collection-name]   (default: slug of the repo folder name)
#
# The script is safe to run again. On a second run, it re-indexes and embeds again.
# Note: `qmd update` has no collection filter, so it re-indexes all qmd collections.
# `qmd embed -c` embeds this collection only.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
slugify() { printf '%s\n' "$1" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g'; }
NAME="$(slugify "${1:-$(basename "$ROOT")}")"

if [ -z "$NAME" ]; then
  echo "error: the collection name is empty after slugify (it needs ASCII letters or digits)." >&2
  echo "Pass a name, for example: scripts/setup-qmd.sh acme-data-platform" >&2
  exit 1
fi

# Fill the placeholders in .claude/project.md (no-op once set). CLAUDE.md imports this file.
# NAME holds only [a-z0-9-], so it is safe in a sed replacement.
PROJECT_FILE="$ROOT/.claude/project.md"
fill_placeholders() {
  if [ ! -f "$PROJECT_FILE" ]; then
    # shellcheck disable=SC2016  # the backticks are Markdown, not command substitution
    printf '# Project\n\n- Project: `{{PROJECT}}`\n- qmd collection: `{{QMD_COLLECTION}}`\n- Description: {{DESCRIPTION}}\n' > "$PROJECT_FILE"
  fi
  sed -e "s/{{PROJECT}}/$NAME/g" -e "s/{{QMD_COLLECTION}}/$NAME/g" "$PROJECT_FILE" > "$PROJECT_FILE.tmp"
  mv "$PROJECT_FILE.tmp" "$PROJECT_FILE"
}

if ! command -v qmd >/dev/null; then
  fill_placeholders
  echo "qmd not found: npm i -g @tobilu/qmd (https://github.com/tobi/qmd)" >&2
  exit 1
fi

# Read the list first. A `qmd … | grep -q` pipe can fail under pipefail when grep exits early.
LIST="$(qmd collection list)"
NL=$'\n'
case "${NL}${LIST}" in
  *"${NL}${NAME} (qmd://"*) EXISTS=1 ;;
  *) EXISTS=0 ;;
esac

if [ "$EXISTS" -eq 1 ]; then
  # `qmd collection show <name>` prints "  Path:     <dir>".
  CPATH="$(qmd collection show "$NAME" | sed -n 's/^[[:space:]]*Path:[[:space:]]*//p')"
  WANT="$ROOT/wiki"
  same=0
  if [ "$CPATH" = "$WANT" ]; then
    same=1
  elif [ -d "$CPATH" ] && [ "$(cd "$CPATH" && pwd -P)" = "$(cd "$WANT" && pwd -P)" ]; then
    same=1
  fi
  if [ "$same" -ne 1 ]; then
    echo "error: qmd collection '$NAME' already exists for a different folder:" >&2
    echo "  $CPATH" >&2
    echo "This project's wiki is: $WANT" >&2
    echo "Pass a different name, for example: scripts/setup-qmd.sh $NAME-2" >&2
    exit 1
  fi
  fill_placeholders
  echo "Collection '$NAME' already exists; re-indexing all qmd collections."
  qmd update
else
  fill_placeholders
  qmd collection add "$ROOT/wiki" --name "$NAME" --mask "**/*.md"
  qmd context add "qmd://$NAME" "LLM-maintained project wiki for $NAME: sources, entities, topics, phases, decisions, analyses"
fi
qmd embed -c "$NAME"

echo "Done. Query with: qmd query \"<question>\" -c $NAME"
