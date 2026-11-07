# Log

Append-only timeline of wiki operations. Entry format: `## [YYYY-MM-DD] <op> | <title>`, where op is init, ingest, skip, refactor, query, lint, promote or schema (see CLAUDE.md).

## [2026-11-02] init | Wiki scaffolded from template
- Created index.md, log.md, overview.md

## [2026-11-07] schema | Ingest-driven TODOs on Kanban board
- Ingest now appends TODO cards (`#todo`, `#todo/follow-up`, `#todo/open-question`, `#todo/suggested`) to the `## TODO` lane of `Progress Board.md`. Other lanes stay human-only.
- Changed: CLAUDE.md (TODOs rules, ingest steps 6–9), .claude/commands/ingest.md, _templates/wiki/source.md, scripts/wiki_lint.py (`todos` special page, board link check), README.md
- Created: wiki/todos.md (Dataview view of open cards)
