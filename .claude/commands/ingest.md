---
description: Ingest raw source(s) into the wiki
argument-hint: <raw/path> | pending [batch]
---
Ingest into the project wiki. Follow the conventions in `CLAUDE.md` and the steps below.

Target: $ARGUMENTS

1. If the target is `pending` or empty, run `python3 scripts/wiki_lint.py --pending` and take the files in order. Otherwise ingest the given path(s) under `raw/`. The queue leaves out the files in `scripts/ingest-skip.txt`. A file marked `(changed)` gets a **re-ingest** (see below), not a new source page.
2. Find what already exists:
   - Run `python3 scripts/wiki_lint.py --index`. In read mode `full`, read `wiki/index.md`. In read mode `sections`, read only Phases, Topics, Entities and Decisions, because a source updates pages of those types. Skip Sources and Analyses. `--pending` already knows which raw files have a source page.
   - Read the last 5 log entries only: `grep -n "^## \[" wiki/log.md | tail -5` gives the line where they start.
3. For each source:
   - Read it in full (text first, then the images in `raw/assets/` it references that matter). If several raw files record one event, for example a meeting note and its transcript, ingest them together into one source page.
   - If I say to skip it, add its path to `scripts/ingest-skip.txt`, append `## [YYYY-MM-DD] skip | <title>` to the log with the reason, and move on.
   - Give me **3–5 key takeaways**, the pages you plan to create or update (mark each one *new* or *update*, and flag any contradictions) and the TODO cards you'll add, with their tags if any. Name every tag you plan to add to `.claude/tags.md`. For a meeting, also give its series and the signal that set it (see **Meeting series** below). Then **stop and wait for my steer**, unless the arguments include `batch`. The cards are added either way, so the list is just for visibility.
   - **Unclear owner.** A transcript can have no speaker labels, or an action can have no clear owner. List those actions separately and ask me who owns each one. Add their cards only after I answer. Do not default to `#suggested`. In batch mode, hold these cards and ask at the end of the batch.
   - Write `wiki/sources/YYYY-MM-DD-<slug>.md` from `_templates/wiki/source.md`, with `raw:` set to the raw path. Set `raw_hash:` to the output of `python3 scripts/wiki_lint.py --hash <raw path>`. For a meeting, set `series:` (see **Meeting series** below).
   - Create or update the entity, topic, phase and decision pages, using the templates in `_templates/wiki/`. A single source often touches 5–15 pages. Follow **Page type** in `CLAUDE.md`: create a page at the 2nd mention or the 1st decision, else keep a bullet on the source page. Set `aliases:` on every page you create, and add a name when a source uses a new one for an existing page (see **Aliases** in `CLAUDE.md`). Set `kind:` on new entity and topic pages (see **Kind**). Tag pages only with tags from `.claude/tags.md`. Add a tag there only when 2+ pages need it, and list each new tag in the log entry (see **Tags**). Give new topic pages the `## Related` Base view from the template. Bump `updated:`, add the source to `sources:`, cite inline, add contradiction callouts and resolve or add open questions. Apply **Writing style** from `CLAUDE.md` to every page you write or touch.
   - Extract TODOs following **TODOs** below. Do this automatically; no steer is needed.
   - Update `wiki/overview.md` if status, scope, timeline or risks changed.
   - Add new pages to `wiki/index.md` and refresh the source counts. In read mode `sections`, read each section before you edit it, using the line ranges from `--index`.
   - Append `## [YYYY-MM-DD] ingest | <source title>` to `wiki/log.md` with the pages created and updated, plus `Cards added: N` and their titles.
4. Refresh the search index: run `qmd update && qmd embed -c <collection>` with the collection in `.claude/project.md`. If `command -v qmd` finds nothing, skip this step.
5. Run `python3 scripts/wiki_lint.py --fix-counts`, then `python3 scripts/wiki_lint.py`, and fix every error you introduced.
6. Finish with a short summary: pages created and updated, open questions raised, TODO cards added or deduped, and any "Looks done: <card> per [[source]]" notices.

## Meeting series

Every meeting source page has a `series:` value: a kebab-case series name, or `none` for a one-off. `/brief` uses it to find the meetings of a series. Run `python3 scripts/wiki_lint.py --series` to list the existing series.

Set the series from the first signal that applies, in this order:
1. **Raw note.** Use the `series:` value in the raw note's frontmatter. An older standup note has `meeting: standup` instead: use that value.
2. **Calendar.** If the raw note holds a calendar recurrence ID, use the series of the other meetings with that ID.
3. **Title.** Remove the date, numbers such as `#4`, and words such as weekly, sync or meeting from the title. If the result matches an existing series name, use that series.
4. **Attendees and cadence.** Compare the attendees with each existing series. If 60% or more match, and the date fits the series cadence (about 7 or 14 days), propose that series.
5. **No match.** Ask me: a new series (propose a name) or a one-off (`none`).

Signals 1 and 2 are certain. For signals 3 and 4, say in the takeaways which signal matched and wait for my steer, also in batch mode. Use an existing series name exactly. Never make a near-duplicate, such as `arch-reviews` next to `arch-review`.

## Re-ingest

A file that `--pending` marks `(changed)` updates its existing source page. Do not create a second page.
1. Find the source page whose `raw:` lists the file.
2. Read the raw file again in full and compare it with the source page.
3. Update the source page. Under `## Summary`, add `> [!note] Updated on re-ingest YYYY-MM-DD` and list what changed in the raw file.
4. Refresh `raw_hash:` with `--hash` and bump `updated:`.
5. Propagate the changes like a normal ingest: entity, topic, phase and decision pages, TODOs, overview, index, qmd and lint.
6. Add cards only for new TODOs. Keep the existing details blocks and their `^todo-` IDs, because cards link to them.
7. Log it as `## [YYYY-MM-DD] ingest | <source title> (re-ingest)`.

## TODOs

Each TODO is a card on `Progress Board.md` that links to a details block on its source page.

**Owner.** The owner is `git config user.name`. In the owner's own notes, the first name, the initials or "I" also mean the owner. Ask me if the name is unset. If the owner of an action is unclear, ask me (see **Unclear owner** above). The answer sets the tag.

**What gets a card.** Add a card only for concrete, still-open work: a verb, a deliverable and a clear done-state.

| Tag | When |
|---|---|
| *(none)* | An action the source gives to the owner, or one they volunteered for. |
| `#follow-up` | Someone owes the owner something they depend on: "Chase <who> for <what>". |
| `#ask` | The owner must get an answer: "Ask <who> about <X>". Other open questions stay under `## Open questions`. |
| `#suggested` | Implied work for the owner that the source doesn't state. Goes to Triage. |

**Never a card:** others' actions the owner doesn't depend on, vague ideas, decisions that need no work, FYIs and status updates, wiki upkeep, and anything already done.

**Details block.** Write it first, under `## Decisions & actions` on the source page:
```
- #todo Add retry logic to the ingestion job @{2026-11-14} ^todo-retry-logic
	- **Why:** nightly loads fail silently when the CRM API times out
	- **Done when:** failed messages land in a dead-letter topic and alert
	- **From:** owner's action, agreed with Ravi
	- **Related:** [[ingestion-pipeline]], [[pubsub-over-dataflow]]
```
- Start the line with `#todo`. It is the hook for the `todo-blocks` CSS snippet. Keep it a plain bullet, never `- [ ]`.
- The line holds the card text: `#todo <title> <tag> @{date} ^todo-<slug>`. Put the card's tag, if any, after the title and before the date. Omit the tag and the date when there is none.
- The ID `^todo-<2–4 word slug>` must be unique on the page.
- Use sub-bullets only, with no blank lines. Fill only the fields the source supports. `**Quote:**` is optional.

**Card.** Then append the card to the bottom of `## Triage` (`#suggested`) or `## TODO` (everything else):
```
- [ ] Add retry logic to the ingestion job @{2026-11-14} [[wiki/sources/2026-11-05-arch-review#^todo-retry-logic|arch review]]
- [ ] Chase Ravi for the CRM API quota #follow-up [[wiki/sources/2026-11-05-arch-review#^todo-api-quota|arch review]]
```
- The tag goes after the title, as on the details line.
- Keep the title under ~60 characters. Add `@{YYYY-MM-DD}` only for a stated deadline.
- Always use the full `wiki/sources/…` path, because a bare name resolves to the raw file. This applies on the board only.

**Board rules.**
- Read `Progress Board.md` and dedupe against every lane, including `## Archive`. If the match is in Triage or TODO, append the new source's link to it. If it's elsewhere, add nothing and mention it.
- `#suggested` cards go only in Triage. Every `#todo` details block needs a card in some lane.
- Your only writes are appending cards and source links in Triage or TODO. Never edit, move, tick or delete a card. The one exception is the board link rewrite that `/refactor` does on a source page rename or merge.
- Never touch the other lanes, the `**Complete**` marker or the settings block.
- If a source says a card's work is done, report "Looks done: <card> per [[source]]" in the summary.

Never modify anything under `raw/`.
