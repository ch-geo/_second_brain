---
description: Ingest raw source(s) into the wiki
argument-hint: <raw/path> | pending [batch]
---
Ingest into the project wiki, following the **Ingest** workflow in `CLAUDE.md`.

Target: $ARGUMENTS

1. If the target is `pending` or empty, run `python3 scripts/wiki_lint.py --pending` and take the files in order. Otherwise ingest the given path(s) under `raw/`. A file marked `(changed)` gets a **re-ingest** (see below), not a new source page.
2. Read `wiki/index.md` and the last 5 log entries so you know what already exists.
3. For each source:
   - Read it in full (text first, then the images in `raw/assets/` it references that matter). If several raw files record one event, for example a meeting note and its transcript, ingest them together into one source page.
   - If I say to skip it, add its path to `scripts/ingest-skip.txt`, append `## [YYYY-MM-DD] skip | <title>` to the log with the reason, and move on.
   - Give me **3–5 key takeaways**, the pages you plan to create or update (mark each one *new* or *update*, and flag any contradictions) and the TODO cards you'll add, with their tags if any. Then **stop and wait for my steer**, unless the arguments include `batch`. The cards are added either way, so the list is just for visibility.
   - **Unclear owner.** A transcript can have no speaker labels, or an action can have no clear owner. List those actions separately and ask me who owns each one. Add their cards only after I answer. Do not default to `#suggested`. In batch mode, hold these cards and ask at the end of the batch.
   - Write `wiki/sources/YYYY-MM-DD-<slug>.md` from `_templates/wiki/source.md`, with `raw:` set to the raw path. Set `raw_hash:` to the output of `python3 scripts/wiki_lint.py --hash <raw path>`.
   - Create or update the entity, topic, phase and decision pages, using the templates in `_templates/wiki/`. Follow **Page type** in `CLAUDE.md`: create a page at the 2nd mention or the 1st decision, else keep a bullet on the source page. Bump `updated:`, add the source to `sources:`, cite inline, add contradiction callouts and resolve or add open questions. Apply **Writing style** from `CLAUDE.md` to every page you write or touch.
   - Extract TODOs following **TODOs** in `CLAUDE.md`. Read `Progress Board.md`, dedupe against every lane (including `## Archive`), and append the new cards: `#suggested` to the bottom of `## Triage`, the rest to the bottom of `## TODO`. Change nothing else on the board. Write each card's details block (`- #todo … ^todo-<slug>` with **Why / Done when / From / Related** sub-bullets) under the source page's `## Decisions & actions` first, then link the card to it with `[[wiki/sources/<page>#^todo-<slug>|label]]`, keeping the full path.
   - Update `wiki/overview.md` if status, scope, timeline or risks changed.
   - Add new pages to `wiki/index.md` and refresh the source counts.
   - Append `## [YYYY-MM-DD] ingest | <source title>` to `wiki/log.md` with the pages created and updated, plus `Cards added: N` and their titles.
4. Refresh the search index: run `qmd update && qmd embed -c <collection>` with the collection in `.claude/project.md`. If `command -v qmd` finds nothing, skip this step.
5. Run `python3 scripts/wiki_lint.py` and fix every error you introduced.
6. Finish with a short summary: pages created and updated, open questions raised, TODO cards added or deduped, and any "Looks done: <card> per [[source]]" notices.

**Re-ingest** of a `(changed)` file:
- Find the source page whose `raw:` lists the file. Update that page. Do not create a new one.
- Under `## Summary`, add `> [!note] Updated on re-ingest YYYY-MM-DD` and list what changed in the raw file.
- Refresh `raw_hash:` with `--hash` and bump `updated:`.
- Propagate the changes like a normal ingest: entity, topic, phase and decision pages, TODOs, overview, index and log. Add cards only for new TODOs. Keep the existing details blocks and their `^todo-` IDs, because cards link to them.
- Log it as `## [YYYY-MM-DD] ingest | <source title> (re-ingest)`.

Never modify anything under `raw/`.
