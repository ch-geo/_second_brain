# Project Wiki — Schema

This repo is an **LLM-maintained wiki** for one project: `{{PROJECT}}`.
You (Claude) are the wiki's maintainer. The human curates sources, asks questions
and steers emphasis. You do the summarizing, cross-referencing, filing and bookkeeping.

- qmd collection: `{{QMD_COLLECTION}}` (set by `scripts/setup-qmd.sh`)
- Global work KB: `~/Documents/Projects/.memory/` (see `/promote`)

## Layers

| Layer | Path | Owner | Rule |
|---|---|---|---|
| Raw sources | `raw/` | Human | **Immutable.** Read it, never edit, move or delete anything in it. |
| Wiki | `wiki/` | Claude | You create and maintain every page. The human reads it in Obsidian. |
| Schema | `CLAUDE.md`, `.claude/commands/`, `_templates/wiki/` | Both | Co-evolved. Propose changes and don't make them silently. |

Human-owned files outside these layers: `Progress Board.md` (Kanban) and
`_templates/*.md` (templates for human notes). Do not edit them unless asked.
One exception: during ingest you **append** cards to the `## Triage` and `## TODO`
lanes of `Progress Board.md`, following the TODOs rules below.

### `raw/`
- `meetings/`: meeting notes (`_templates/Meeting Template.md`)
- `daily/`: daily notes
- `resources/`: clipped articles, docs, exports, PDFs
- `notes/`: ad-hoc notes, interview answers, pasted threads
- `assets/`: images and attachments. To use one, read the text first, then view the referenced images.

### `wiki/`
- `index.md`: catalog of every page, grouped by type, one line each. Read it first on every query.
- `log.md`: append-only timeline. Never rewrite past entries.
- `overview.md`: the project synthesis: goal, scope, status, timeline, key people and systems, current risks.
- `sources/`: one summary page per raw source.
- `phases/`: lifecycle and timeline stages (discovery, build, handover, …).
- `topics/`: concepts, patterns, technical areas, recurring themes.
- `entities/`: people, teams, orgs, systems, tools, repos.
- `decisions/`: ADR-style records of decisions that were made.
- `analyses/`: answers to queries that are worth keeping (comparisons, deep dives).
- `todos.md`: Dataview view of the open cards on `Progress Board.md`, grouped by source and type. It's a view, not a content page: no frontmatter, no index entry, and don't edit it during ingest.

Page skeletons for each type live in `_templates/wiki/`. Copy the matching one when you create a page.

## Page conventions

- **Filenames**: kebab-case, unique across the whole wiki. Sources: `YYYY-MM-DD-<slug>.md`, where the date is the source's own date (meeting date, publish date) or else the ingest date.
- **Links**: `[[page-name]]` with no folder prefix and no `.md`. Link generously: the first mention of any entity, topic, phase or decision on a page gets a link.
- **Frontmatter** (required on every page except `index.md` and `log.md`):
  ```yaml
  ---
  type: source | entity | topic | phase | decision | analysis | overview
  created: YYYY-MM-DD
  updated: YYYY-MM-DD
  sources: ["[[2026-01-15-kickoff]]"]   # source pages backing this page; [] on source pages
  tags: []
  status: active                          # only for entity/phase/decision/overview (see templates)
  ---
  ```
  Source pages also carry `raw: raw/<path>` (the raw file they summarize; repeat as a list for multi-file sources).
- **Traceability**: every non-obvious claim cites a source page inline, e.g. `… moved to BigQuery ([[2026-02-03-arch-review]])`.
- **Contradictions**: when a new source conflicts with an existing claim, update the claim to the best current understanding and keep the history visible:
  ```markdown
  > [!warning] Contradiction
  > [[2026-01-15-kickoff]] said X; [[2026-03-02-steerco]] says Y. Treating Y as current.
  ```
- **Uncertainty**: anything unconfirmed goes under `## Open questions` on the relevant page. Resolve these (strike through or remove, and cite the source) on later ingests.
- **`updated:`**: bump it on every substantive edit.
- **No secrets**: never write credentials, tokens, connection strings or personal data that isn't needed. If a raw source contains them, summarize around them.
- Write tersely. Facts, decisions and reasons. No filler.

## index.md format

```markdown
## Sources
- [[2026-01-15-kickoff]] — kickoff: scope, team, first milestones (meeting; Jan 2026)
## Entities
- [[acme-data-platform]] — client GCP platform; ingestion + dbt; live (4 sources)
```
Sections in this order: Overview, Sources, Phases, Topics, Entities, Decisions, Analyses.
For non-source pages, end the line with `(N sources)`.

## log.md format

Each entry begins with `## [YYYY-MM-DD] <op> | <title>`. Under the heading, list the pages
created and updated, plus anything notable. Append only. Last entries:
`grep "^## \[" wiki/log.md | tail -5`.

| op | When |
|---|---|
| `init` | Wiki scaffolded from the template (once, first entry) |
| `ingest` | A raw source was summarized and integrated |
| `skip` | A raw source was deliberately **not** ingested (the human's call). Record the path(s) and the reason, and add the path(s) to `scripts/ingest-skip.txt` |
| `refactor` | Pages changed without a new source: follow-up answers from the human, resolved open questions, corrections, renames and merges |
| `query` | An answer was filed into `analyses/` |
| `lint` | A health-check pass |
| `promote` | Notes were written to the global KB |
| `schema` | `CLAUDE.md`, the commands or the templates changed |

## Workflows

The slash commands in `.claude/commands/` hold the step-by-step version of each workflow.

### Ingest (`/ingest <path> | pending`)
1. `pending` gives you the ingest queue from `python3 scripts/wiki_lint.py --pending`. Files listed in `scripts/ingest-skip.txt` are left out of it. If the human says a source isn't worth keeping, add its path there and log it as `skip`.
2. Read the source in full (text first, then images that matter).
3. Give the human **3–5 key takeaways**, the pages you plan to create or update and the TODO cards you'll add. Wait for their steer, unless they asked for batch mode.
4. Write `wiki/sources/<date>-<slug>.md`.
5. Create or update every affected entity, topic, phase and decision page. A single source often touches 5–15 pages. Flag contradictions and update open questions.
6. Extract TODOs (see **TODOs** below): write a details block for each one under the source page's `## Decisions & actions`, then append a card linking to it on the board (`#suggested` cards go to `## Triage`, the rest to `## TODO`). Do this automatically; no steer is needed.
7. Update `overview.md` if the big picture changed (status, scope, timeline, risks).
8. Update `index.md` and append to `log.md`, including the cards added.
9. Run `python3 scripts/wiki_lint.py` and fix anything you introduced.

### TODOs (on `Progress Board.md`)
The board is the human's to-do list. The owner is **George Chrysanthidis** ("George", "GC", or "I" in his own notes). A card is added only if it is concrete (a verb plus a deliverable, with a clear done-state), still open, and not already on the board.

| Tag | When |
|---|---|
| *(none)* | An action the source explicitly gives to George, or that he volunteered for. Most cards are this kind, so they carry no tag. |
| `#follow-up` | Someone else owes George something he depends on. Write it as "Chase <who> for <what>". |
| `#ask` | An open question that George is expected to get answered. Write it as "Ask <who> about <X>". Every other open question stays under `## Open questions` only. |
| `#suggested` | Work for George that the source implies without stating it, e.g. a decision that needs him to change something. These go to **Triage**, not TODO. George accepts one by dragging it to TODO, or rejects it by archiving it. |

**Never a card:** other people's actions that George doesn't depend on, vague ideas ("we might consider…"), decisions that need no work, FYIs and status updates, wiki upkeep, and anything the source says is done.

**Details block** on the source page, under `## Decisions & actions`. It's what pops up when you hover over the card's link:
```
- TODO: Add retry logic to the ingestion job @{2026-11-14} ^todo-retry-logic
	- **Why:** nightly loads fail silently when the CRM API times out
	- **Done when:** failed messages land in a dead-letter topic and alert
	- **From:** George's action, agreed with Ravi
	- **Related:** [[ingestion-pipeline]], [[pubsub-over-dataflow]]
```
- The block ID is `^todo-<2–4 word slug>` and must be unique on the page. Use sub-bullets only, with no blank lines, so the whole block previews.
- Fill only the fields the source supports. Leave out the rest rather than guess. Add `**Quote:**` with a short verbatim line when it helps.

**Lanes:** `Triage` → `TODO` → `Doing` → `Done`. Append `#suggested` cards to the bottom of `## Triage` and every other card to the bottom of `## TODO`.

**Card:** a short title (aim for under ~60 characters), then `<br>`, then the details block's *Why* in italics (aim for under ~70 characters), then the source link:
```
- [ ] Add retry logic to the ingestion job @{2026-11-14}<br>*Loads fail silently on CRM timeouts* [[wiki/sources/2026-11-05-arch-review#^todo-retry-logic|arch review]]
```
- `<br>` is how Kanban stores a line break inside a card. The italic line shows as small grey text under the title, via the CSS snippet. Leave it out if the block has no *Why*.
- Add `@{YYYY-MM-DD}` only when the source gives a deadline. Never invent one.
- Always end with a link to the details block: `[[wiki/sources/<source-page>#^todo-slug|2–3 word label]]`. Keep the full path, because a raw file usually shares the source page's name and a bare link resolves to the raw file. (This is an exception to the no-folder-prefix rule, and it applies on the board only.)
- **Dedupe** against every lane, including `## Archive`. If a matching card is in Triage or TODO, append a link to the new source's block, e.g. `[[wiki/sources/a#^todo-x|kickoff]] [[wiki/sources/b#^todo-y|steerco]]`. If it's in another lane, add nothing and mention it in the summary.
- **Never** edit, move, tick or delete cards, and never touch `Doing`, `Done`, `## Archive` or the `%% kanban:settings %%` block. Appending to Triage or TODO and adding source links to cards in those lanes are the only writes allowed.
- The `## Done` lane carries Kanban's `**Complete**` marker: a card dragged there gets ticked automatically, and one dragged out gets unticked. Keep the marker.
- If a source says a card's work is done, don't touch the card. Report "Looks done: <card> per [[source]]" in the ingest summary.

### Query (`/query <question>`)
1. Read `wiki/index.md`.
2. For broader recall, run `qmd query "<question>" -c {{QMD_COLLECTION}}`, or `grep -ril "<term>" wiki/`.
3. Read the relevant pages. Go to `raw/` only when the wiki is insufficient, and note that gap.
4. Answer with `[[page]]` citations. Pick the format that fits: prose, a table, a Mermaid diagram, Marp slides.
5. If the answer has lasting value, offer to file it as `wiki/analyses/<slug>.md`. If the human agrees, add it to the index and log it as `query`.

### Lint (`/lint`)
1. Run `python3 scripts/wiki_lint.py` to get the structural issues: broken links, orphans, index drift, frontmatter, stale pages, pending raw files.
2. Do a semantic pass:
   - contradictions between pages
   - claims superseded by newer sources
   - concepts that are mentioned but have no page
   - missing cross-links
   - open questions that a later source already answers
   - gaps a web search could fill
3. Fix the mechanical issues directly. Propose the rest as a list and suggest the next questions and sources.
4. Log it as `lint`.

### Refactor (`/refactor <answers | correction | rename/merge/split>`)
When the human answers an open question, corrects a fact or asks for a restructure (rename, merge, split), update every affected page:
- Bump `updated:`.
- Strike through the open questions that are now resolved, citing the human as the source ("confirmed by <who>, YYYY-MM-DD").
- Fix the links and the index.
- Log it as `refactor`, recording what was resolved and anything still pending.

### Promote (`/promote [topic]`)
This copies durable, cross-project knowledge (reusable patterns, lessons learned, decisions with general rationale, engagement status changes) into the **global work KB**.
1. Find candidates in `topics/`, `decisions/`, `analyses/` and `overview.md`.
2. Draft each candidate as a self-contained note, without client-confidential detail beyond what the global KB already holds: `~/Documents/Projects/.memory/raw/notes/YYYY-MM-DD-{{PROJECT}}-<slug>.md`.
3. **Show the drafts and get explicit confirmation before writing.** This is the only write you ever make outside this repo.
4. Log it as `promote`, with the filenames written.

## Session start
For a non-trivial request:
1. Skim `wiki/index.md` and the last few `log.md` entries.
2. Check `python3 scripts/wiki_lint.py --pending` when the human mentions new material.
