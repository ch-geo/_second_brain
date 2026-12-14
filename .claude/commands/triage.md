---
description: Walk the Triage cards one at a time and record accept, reject or edit
argument-hint: (no arguments)
---
Walk me through the cards in the `## Triage` lane of `Progress Board.md`, one at a time. Follow the conventions in `CLAUDE.md` and **TODOs** in `.claude/commands/ingest.md`.

You never move, tick, edit or delete a card. You tell me what to do on the board. You may change only the details blocks on source pages.

1. Read `Progress Board.md` and list the cards under `## Triage`, top to bottom. If the lane is empty, say so and stop.
2. For each card:
   - Show the card text. Then open its `[[wiki/sources/<page>#^todo-<slug>]]` link and quote the details block with its sub-bullets. If the link or the block is missing, say so.
   - If another lane has a duplicate, or a later source says the work is done, say so in one line.
   - Ask me: **accept**, **reject** or **edit**. Wait for my answer.
   - **Accept:** tell me to remove `#suggested` from the card text and drag the card to `## TODO`. Remove `#suggested` from the details line too, so the two match.
   - **Reject:** tell me to archive the card (Kanban: *Archive card*). Archive is better than delete, because ingest dedupes against `## Archive` and does not add the card again. Change nothing in the wiki.
   - **Edit:** take my new title, tag, due date or done-state. Update the details block on the source page: the `#todo` line and the sub-bullets. Keep the `^todo-` ID, because the card links to it. Bump `updated:`. Then give me the new card text to paste and the lane to drag the card to.
3. At the end, summarise in a table: card, decision, and what I must do on the board. Then list the source pages you changed.
4. If you changed a source page:
   - Refresh the search index: run `qmd update && qmd embed -c <collection>` with the collection in `.claude/project.md`. If `command -v qmd` finds nothing, skip this step.
   - Run `python3 scripts/wiki_lint.py --fix-counts`, then `python3 scripts/wiki_lint.py`, and fix every error you introduced.
   - Append `## [YYYY-MM-DD] refactor | Triage of N cards` to `wiki/log.md`, with the pages updated and the count of accepted, rejected and edited cards.

Never modify anything under `raw/`.
