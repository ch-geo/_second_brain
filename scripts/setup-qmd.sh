#!/usr/bin/env bash
# Register this project's wiki/ as a qmd collection and fill the CLAUDE.md placeholders.
# Usage: scripts/setup-qmd.sh [collection-name]   (default: slug of the repo folder name)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
slugify() { echo "$1" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g'; }
NAME="$(slugify "${1:-$(basename "$ROOT")}")"

# Fill placeholders (no-op once set).
perl -pi -e "s/\{\{PROJECT\}\}/$NAME/g; s/\{\{QMD_COLLECTION\}\}/$NAME/g" \
  "$ROOT/CLAUDE.md" "$ROOT/.claude/commands/"*.md 2>/dev/null || true

command -v qmd >/dev/null || { echo "qmd not found: npm i -g @tobilu/qmd (https://github.com/tobi/qmd)" >&2; exit 1; }

if qmd collection list 2>/dev/null | grep -q "^${NAME} (qmd://"; then
  echo "Collection '$NAME' already exists; re-indexing."
  qmd update
else
  qmd collection add "$ROOT/wiki" --name "$NAME" --mask "**/*.md"
  qmd context add "qmd://$NAME" "LLM-maintained project wiki for $NAME: sources, entities, topics, phases, decisions, analyses"
fi
qmd embed -c "$NAME"

echo "Done. Query with: qmd query \"<question>\" -c $NAME"
