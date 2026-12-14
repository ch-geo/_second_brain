# Project Wiki — Schema

This repo is an **LLM-maintained wiki** for one project: the project in `.claude/project.md`.
You (Claude) are the wiki's maintainer. The human curates sources, asks questions
and steers emphasis. You do the summarizing, cross-referencing, filing and bookkeeping.

@.claude/project.md

- qmd collection: the collection in `.claude/project.md` (set by `scripts/setup-qmd.sh`)

## Layers

| Layer | Path | Owner | Rule |
|---|---|---|---|
| Raw sources | `raw/` | Human | **Immutable.** Read it, never edit, move or delete anything in it. |
| Wiki | `wiki/` | Claude | You create and maintain every page. The human reads it in Obsidian. |
| Schema | `CLAUDE.md`, `.claude/commands/`, `_templates/wiki/` | Both | Co-evolved. Propose changes and don't make them silently. |

Human-owned files outside these layers: `Progress Board.md` (Kanban) and
`_templates/*.md` (templates for human notes). Do not edit them unless asked.
Two exceptions on `Progress Board.md`:
- During ingest you **append** cards to the `## Triage` and `## TODO` lanes, following the TODOs rules below.
- When a refactor renames or merges a source page, you rewrite the board links to that page. See **Refactor**.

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
- **Page type**: pick the type by what the thing is.
  - Entity: a named thing you can point at (person, team, system, repo).
  - Topic: an idea, pattern or recurring theme.
  - Decision: a choice between alternatives, with a reason.
  - Create a page at the 2nd mention of a thing, or when a source records its 1st decision. Until then, keep the point as a bullet on the source page.
- **Multi-file sources**: group raw files into one source page when they record one event, for example a meeting note and its transcript. List each file under `raw:`.
- **Links**: `[[page-name]]` with no folder prefix and no `.md`. Link generously: the first mention of any entity, topic, phase or decision on a page gets a link.
- **Frontmatter** (required on every page except `index.md` and `log.md`):
  ```yaml
  ---
  type: source | entity | topic | phase | decision | analysis | overview
  created: YYYY-MM-DD
  updated: YYYY-MM-DD
  sources: ["[[2026-01-15-kickoff]]"]   # source pages backing this page; [] on source pages
  tags: []
  status: active                          # only for entity/phase/decision/overview (values below)
  ---
  ```
  `status:` values per type. Other types have no `status:`.
  - entity: `active | inactive`
  - phase: `planned | active | done`
  - decision: `proposed | accepted | superseded`. A superseded decision also carries `superseded_by: "[[new-decision]]"`.
  - overview: `active | closed`

  Some types have more fields: decision `date:`, phase `start:` and `end:`, analysis `question:`, overview `client:`, `role:`, `start:` and `end:`. The templates in `_templates/wiki/` show them.
  Source pages also carry `raw: raw/<path>` (the raw file they summarize; repeat as a list for multi-file sources).
  They also carry `raw_hash: sha256:<12 hex>`, the output of `python3 scripts/wiki_lint.py --hash <path>`. For a multi-file source, give a list in the same order as `raw:`.
- **Traceability**: every non-obvious claim cites a source page inline, e.g. `… moved to BigQuery ([[2026-02-03-arch-review]])`.
  An answer from the human also satisfies this rule. Cite it inline as `(confirmed by <who>, YYYY-MM-DD)`, and record it in the `refactor` log entry.
- **Contradictions**: when a new source conflicts with an existing claim, update the claim to the best current understanding and keep the history visible:
  ```markdown
  > [!warning] Contradiction
  > [[2026-01-15-kickoff]] said X; [[2026-03-02-steerco]] says Y. Treating Y as current.
  ```
- **Uncertainty**: anything unconfirmed goes under `## Open questions` on the relevant page. Resolve these (strike through or remove, and cite the source) on later ingests.
- **`updated:`**: bump it on every substantive edit.
- **No secrets**: never write credentials, tokens, connection strings or personal data that isn't needed. If a raw source contains them, summarize around them.
- Write tersely. Facts, decisions and reasons. No filler. Follow **Writing style** below.

## Writing style

Two frameworks apply to every page you write. Minto's Pyramid Principle sets the structure and ASD-STE100 Simplified Technical English governs the sentences.

**Structure (Minto Pyramid)**
- **Answer first.** Open every page and section with its main point: what it says, decides or concludes. Then give the support.
- **SCQ for context.** Give context as Situation, then Complication, then the implied Question. The Answer comes first, as above. Use it on decision pages and analyses.
- **Pyramid grouping.** A parent bullet summarises its children. Sibling bullets don't overlap and together cover the parent.
- **Logical order.** Order siblings by time, by structure (e.g. architecture layers) or by importance.
- **Numbers in outcomes.** Consequences, Deliverables, Outcome and results carry a number. If the source gives none, add an open question instead of a vague claim.

**Sentences (ASD-STE100)**
- **Length.** One idea per sentence. At most 20 words in procedures and 25 in descriptions.
- **Paragraphs.** At most 6 sentences, starting with the topic sentence.
- **Voice.** Active, naming who does the action ("Ravi moved the job to BigQuery", not "the job was moved").
- **Procedures.** Imperative commands, one action per step.
- **Terms.** One word per meaning, used the same way everywhere. A wiki page name is the term for its concept: link it, don't use a synonym.
- **Grammar.** Simple tenses and articles included. Avoid unclear -ing forms, phrasal verbs, and strings of more than three nouns.
- **Word choice.** Specific, not vague. Write "40 min → 6 min", not "significantly improved".
- **Exempt.** Quotes (`> …`, `**Quote:**`) and anything in `raw/` keep their original wording.

`python3 scripts/wiki_lint.py --style` flags long sentences and vague words as warnings.

## index.md format

```markdown
## Sources
- [[2026-01-15-kickoff]] — kickoff: scope, team, first milestones (meeting; Jan 2026)
## Entities
- [[acme-data-platform]] — client GCP platform; ingestion + dbt; live (4 sources)
```
Sections in this order: Overview, Sources, Phases, Topics, Entities, Decisions, Analyses.
For non-source pages, end the line with `(N sources)`. N is the length of the page's `sources:` list. The overview line has no count.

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
| `schema` | `CLAUDE.md`, the commands or the templates changed |

## Workflows

The slash commands in `.claude/commands/` hold the step-by-step version of each workflow.

### Ingest (`/ingest <path> | pending`)
1. `pending` gives you the ingest queue from `python3 scripts/wiki_lint.py --pending`. Files listed in `scripts/ingest-skip.txt` are left out of it. If the human says a source isn't worth keeping, add its path there and log it as `skip`.
   - A file marked `(changed)` has a source page already, but its hash changed. Re-ingest it: update that source page and do not create a new one. See **Re-ingest** below.
2. Read the source in full (text first, then images that matter).
3. Give the human **3–5 key takeaways**, the pages you plan to create or update and the TODO cards you'll add. Wait for their steer, unless they asked for batch mode.
   - Some actions have no clear owner, for example in a transcript without speaker labels. List them and ask the human who owns each one. Add their cards only after the answer, and do not default to `#suggested`.
4. Write `wiki/sources/<date>-<slug>.md`. Set `raw_hash:` from `python3 scripts/wiki_lint.py --hash <path>`.
5. Create or update every affected entity, topic, phase and decision page. A single source often touches 5–15 pages. Flag contradictions and update open questions. Apply **Writing style** to every page you write or touch.
6. Extract TODOs (see **TODOs** below): write a details block for each one under the source page's `## Decisions & actions`, then append a card linking to it on the board (`#suggested` cards go to `## Triage`, the rest to `## TODO`). Do this automatically; no steer is needed.
7. Update `overview.md` if the big picture changed (status, scope, timeline, risks).
8. Update `index.md` and append to `log.md`, including the cards added.
9. Refresh the search index: run `qmd update && qmd embed -c <collection>` with the collection in `.claude/project.md`. Skip this step when qmd isn't installed.
10. Run `python3 scripts/wiki_lint.py` and fix anything you introduced.

### Re-ingest (a `(changed)` file)
A changed raw file updates its existing source page. Do not create a second page.
1. Read the raw file again in full and compare it with the source page.
2. Update the source page. Under `## Summary`, add the note `> [!note] Updated on re-ingest YYYY-MM-DD`, followed by what changed.
3. Refresh `raw_hash:` and bump `updated:`.
4. Propagate the changes like a normal ingest: steps 5–10. Add cards only for new TODOs, and keep the existing details blocks and their IDs.
5. Log it as `ingest`, with "(re-ingest)" in the title.

### TODOs (on `Progress Board.md`)
The owner is `git config user.name` (also first name, initials, or "I" in their own notes); ask if it's unset.
Add a card only for concrete, still-open work: a verb, a deliverable and a clear done-state.
If the owner of an action is unclear, ask the human (see Ingest step 3). The owner's answer sets the tag.

| Tag | When |
|---|---|
| *(none)* | An action the source gives to the owner, or one they volunteered for. |
| `#follow-up` | Someone owes the owner something they depend on: "Chase <who> for <what>". |
| `#ask` | The owner must get an answer: "Ask <who> about <X>". Other open questions stay under `## Open questions`. |
| `#suggested` | Implied work for the owner that the source doesn't state. Goes to Triage. |

**Never a card:** others' actions the owner doesn't depend on, vague ideas, decisions that need no work, FYIs and status updates, wiki upkeep, and anything already done.

**Details block**, under `## Decisions & actions` on the source page:
```
- #todo Add retry logic to the ingestion job @{2026-11-14} ^todo-retry-logic
	- **Why:** nightly loads fail silently when the CRM API times out
	- **Done when:** failed messages land in a dead-letter topic and alert
	- **From:** owner's action, agreed with Ravi
	- **Related:** [[ingestion-pipeline]], [[pubsub-over-dataflow]]
```
- Start the line with `#todo` (it's the hook for the `todo-blocks` CSS snippet; keep it a plain bullet, never `- [ ]`). The ID `^todo-<2–4 word slug>` must be unique on the page. Use sub-bullets only, with no blank lines.
- The line holds the card text: `#todo <title> <tag> @{date} ^todo-<slug>`. Put the card's tag, if any, after the title and before the date. Omit the tag and the date when there is none.
- Fill only the fields the source supports. `**Quote:**` is optional.

**Card**, appended to the bottom of `## Triage` (`#suggested`) or `## TODO` (everything else):
```
- [ ] Add retry logic to the ingestion job @{2026-11-14} [[wiki/sources/2026-11-05-arch-review#^todo-retry-logic|arch review]]
- [ ] Chase Ravi for the CRM API quota #follow-up [[wiki/sources/2026-11-05-arch-review#^todo-api-quota|arch review]]
```
- The tag goes after the title, as on the details line.
- Keep the title under ~60 characters. Add `@{YYYY-MM-DD}` only for a stated deadline.
- Always use the full `wiki/sources/…` path, because a bare name resolves to the raw file. This applies on the board only.
- Dedupe across all lanes, including Archive. If the match is in Triage or TODO, append the new source's link to it. If it's elsewhere, add nothing and mention it.
- `#suggested` cards go only in Triage. Every `#todo` details block needs a card in some lane.
- Your only writes are appending cards and source links in Triage or TODO. Never edit, move, tick or delete a card. One exception: a source page rename or merge (see **Refactor**). Never touch the other lanes, the `**Complete**` marker or the settings block.
- If a source says a card's work is done, report "Looks done: <card> per [[source]]" in the summary.

### Query (`/query <question>`)
1. Read `wiki/index.md`.
2. For broader recall, run `qmd query "<question>" -c <collection>` with the collection in `.claude/project.md`, or `grep -ril "<term>" wiki/`.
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
   - **Writing style** breaks: pages that don't open with their main point, outcomes without numbers, synonyms for an existing page name, and the `--style` warnings
3. Fix the mechanical issues directly. Propose the rest as a list and suggest the next questions and sources.
4. Log it as `lint`.

### Refactor (`/refactor <answers | correction | rename/merge/split>`)
When the human answers an open question, corrects a fact or asks for a restructure (rename, merge, split), update every affected page:
- Bump `updated:`.
- Strike through the open questions that are now resolved, citing the human as the source ("confirmed by <who>, YYYY-MM-DD").
- Fix the links and the index.
- On a rename or merge of a source page, also rewrite the link targets to it on `Progress Board.md`, in every lane. Change only the `wiki/sources/<page>` part, plus the `#^todo-…` anchor if the merge gave the block a new ID. Change nothing else on the card.
- Refresh the search index: run `qmd update && qmd embed -c <collection>` with the collection in `.claude/project.md`. Skip this step when qmd isn't installed.
- Run `python3 scripts/wiki_lint.py` and fix anything you introduced.
- Log it as `refactor`, recording what was resolved and anything still pending.

## Session start
For a non-trivial request:
1. Skim `wiki/index.md` and the last few `log.md` entries.
2. Check `python3 scripts/wiki_lint.py --pending` when the human mentions new material.
