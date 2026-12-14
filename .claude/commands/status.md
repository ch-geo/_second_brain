---
description: Digest of recent wiki activity, open cards and pending sources
argument-hint: [days=7]
---
Give me a status digest of the project wiki. Follow the conventions in `CLAUDE.md` and the steps below. This command is read-only until step 7.

Period: $ARGUMENTS (a number of days; the default is 7)

1. Set the period: from today minus N days to today.
2. Read `wiki/log.md` and take the entries dated in the period. Count them by op.
3. Collect the pages created and updated in the period from those entries. If the log looks incomplete, check `git log --since=<start> --name-status -- wiki/`.
4. Find the open questions added and resolved in the period:
   - Run `git diff $(git rev-list -1 --before=<start> HEAD) -- wiki/`. Without such a commit, diff against the empty tree.
   - Added: new lines under `## Open questions`. Resolved: lines that became `~~…~~` or that the diff removed from those sections.
5. Read `Progress Board.md`. Count the open cards by lane (Triage, TODO, In Progress) and by tag (none, `#follow-up`, `#ask`, `#suggested`). List the cards that are overdue or due within 7 days.
6. Run `python3 scripts/wiki_lint.py` and take the stale pages. Run `python3 scripts/wiki_lint.py --pending` and take the pending raw files, including the ones marked `(changed)`.
7. Reply in chat with this layout:
   - **Headline**: 1–2 sentences: the main change in the period and the main risk.
   - **Activity**: log entries by op, then the pages created and updated, as `[[page]]` links.
   - **Open questions**: added and resolved, each with its page.
   - **Cards**: a lane × tag table of counts, then the overdue and due-soon cards.
   - **Stale pages** and **Pending raw files**.
   - **Next steps**: 2–4 actions, for example `/ingest pending`, `/triage` or `/refactor` for the oldest open questions.
8. Offer to file the digest as `wiki/analyses/status-YYYY-MM-DD.md` (template `_templates/wiki/analysis.md`, `question: "Status for the last N days"`). If I agree, add it to the index and append `## [YYYY-MM-DD] query | Status for the last N days` to the log.

Never write to the wiki or the board unless I agree in step 8.
