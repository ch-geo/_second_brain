---
description: Apply answers, corrections or restructures to the wiki without a new source
argument-hint: <answers | correction | rename/merge/split request>
---
Update the project wiki without a new raw source. Follow the conventions in `CLAUDE.md` and the steps below.

Input: $ARGUMENTS

1. Work out what kind of change this is:
   - **answers** to open questions
   - a **correction** of a fact
   - a **restructure**: rename, merge or split pages
   - a **retag**: rename, merge or drop tags in `.claude/tags.md`
   If the input is empty, read the `## Open questions` sections across `wiki/` and ask me the most important ones first.
2. Find every affected page: read `wiki/index.md` (in index read mode `sections`, only the sections of the page types involved; see **Reading the index** in `CLAUDE.md`), then `grep -rl "<term>" wiki/` (or `qmd query`) for each fact, name or page involved.
3. Show me the plan: each change per page, with resolved questions marked as resolved, still-open ones marked as still open, and new contradictions flagged. Then **stop and wait for my go**, unless the change is a single, unambiguous fact.
4. Apply it:
   - **Answers and corrections:** update the claim on every page that states it. Resolve each open question that the answer settles. Strike through each resolved open question and append "confirmed by <who>, YYYY-MM-DD" (me, or whoever I say confirmed it). Cite the updated claim inline the same way: `(confirmed by <who>, YYYY-MM-DD)`. This citation satisfies the traceability rule, so no source page is needed. Where a correction overturns something a source said, add a `> [!warning] Contradiction` callout.
   - **Rename:** `git mv` the page, then rewrite every `[[old-name]]` link across `wiki/` to the new name.
   - **Merge:** fold the content into the surviving page, take the union of their `sources:`, repoint all links and delete the absorbed page. For a source page, move its `^todo-` details blocks to the surviving page with their IDs. If an ID clashes with one on the surviving page, give the moved block a new ID.
   - **Board links (rename or merge of a source page only):** in `Progress Board.md`, rewrite each `[[wiki/sources/<old>#^todo-…|…]]` target to the new page. Do this in every lane. Change only the page path, plus the anchor if the merge gave the block a new ID. Keep the label, and change nothing else on the card. This is the only edit to existing cards that you may make.
   - **Meeting series (rename, merge or backfill):** set the new `series:` value on every source page of the old series. List them with `python3 scripts/wiki_lint.py --series <old>`. To backfill, set `series:` on each meeting source page that the linter flags. Raw notes keep their old value, so tell me which ones to change.
   - **Split:** create the new pages from `_templates/wiki/`, move the content across and update the links.
   - **Retag:** change the tag in `.claude/tags.md`, then on every page that uses it. Find them with `grep -rl "<namespace>/<value>" wiki/`. Don't bump `updated:` for a tag change only.
   - Bump `updated:` on every touched page.
   - Apply **Writing style** from `CLAUDE.md` to the text you write or rewrite.
   - Update `wiki/overview.md` if the big picture changed.
5. Update `wiki/index.md` (entries, one-liners, source counts).
6. Refresh the search index: run `qmd update && qmd embed -c <collection>` with the collection in `.claude/project.md`. If `command -v qmd` finds nothing, skip this step.
7. Run `python3 scripts/wiki_lint.py --fix-counts`, then `python3 scripts/wiki_lint.py`, and fix every error you introduced.
8. Append to `wiki/log.md`:
   ```
   ## [YYYY-MM-DD] refactor | <title>
   - Updated: [[...]]
   - Resolved: <questions answered>
   - Pending: <anything still open>
   ```

Never modify anything under `raw/`.
