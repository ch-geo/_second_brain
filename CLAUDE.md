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

The human owns `Progress Board.md` (Kanban) and `_templates/*.md` (note templates). Do not edit them unless asked, except as **TODOs** below allows.
`Home.md` and `_bases/` are schema files: the human's Bases views over the wiki frontmatter. Never edit them during ingest.

- `raw/`: `meetings/`, `daily/`, `resources/` (articles, docs, PDFs), `notes/` and `assets/` (images: read the text first, then the images it references).
- `wiki/`: `index.md` (read it first on every query, see **Reading the index**), `log.md` (append-only), `overview.md` (goal, scope, status, timeline, people, systems, risks) and one folder per page type: `sources/`, `phases/`, `topics/`, `entities/`, `decisions/` (ADR-style), `analyses/` (query answers worth keeping). Copy new pages from `_templates/wiki/`.
- `wiki/todos.md` is a Dataview view of the open cards: no frontmatter, no index entry, never edit it during ingest.

## Page conventions

- **Filenames**: kebab-case, unique across the wiki. Sources: `YYYY-MM-DD-<slug>.md`, with the source's own date, else the ingest date.
- **Page type**: entity = a named thing you can point at (person, team, system, repo). Topic = an idea, pattern or recurring theme. Decision = a choice between alternatives, with a reason. Phase = a lifecycle stage. Create a page at the 2nd mention of a thing, or when a source records its 1st decision. Until then, keep the point as a bullet on the source page.
- **Multi-file sources**: raw files that record one event share one source page, for example a meeting note and its transcript.
- **Aliases**: every page except `index.md` and `log.md` has at least one alias in `aliases:`. Obsidian Quick Switcher and link autocomplete use it.
  - Entities and topics: the plain names people use, e.g. `Plukon`, `Atlantis`.
  - Sources: a readable title with the month, e.g. `Kickoff (Jan 2026)`.
  - An alias is unique across the wiki and never matches another page's file name (case does not matter). It has no `| # [ ] ^` characters.
- **Kind**: entity and topic pages say what they are in `kind:`. Entity: `person | team | org | client | system | tool | repo`. Topic: `pattern | lesson | concept`. Other page types have no `kind:`.
- **Tags**: tags hold cross-cutting facets only, as `<namespace>/<value>`, e.g. `tech/gcp`, `client/acme`.
  - Namespaces: `client/` (the client or organisation), `tech/` (platforms, tools, languages), `theme/` (non-tech subjects, e.g. `theme/handover`), `process/` (workflow markers).
  - Use only the tags in `.claude/tags.md`. Add a tag there only when 2+ pages need it, and name each new tag in the ingest summary and the log entry.
  - The kind of a page never goes in a tag: use `kind:`.
- **Topic hubs**: every topic page has a `## Related` section with the Base view from `_templates/wiki/topic.md`. It lists the pages that share a tag. Don't write link lists there.
- **Links**: `[[page-name]]`, no folder, no `.md`. Link the first mention of any entity, topic, phase or decision on a page.
- **Frontmatter** (every page except `index.md` and `log.md`):
  ```yaml
  ---
  type: source | entity | topic | phase | decision | analysis | overview
  created: YYYY-MM-DD
  updated: YYYY-MM-DD
  sources: ["[[2026-01-15-kickoff]]"]   # source pages backing this page; [] on source pages
  tags: ["tech/gcp"]                     # namespaced, from .claude/tags.md; see Tags
  aliases: ["Kickoff (Jan 2026)"]       # 1+ plain names; see Aliases
  kind: pattern                           # only for entity/topic; see Kind
  open_questions: 0                       # pages with an Open questions section; set by --fix-counts
  status: active                          # only for entity/phase/decision/overview
  ---
  ```
  - `status:` values: entity `active | inactive`; phase `planned | active | done`; decision `proposed | accepted | superseded`, plus `superseded_by: "[[new-decision]]"` when superseded; overview `active | closed`.
  - Type-specific fields: entity and topic `kind:`; decision `date:`; phase `start:`, `end:`; analysis `question:`; overview `client:`, `role:`, `start:`, `end:`. The templates show them.
  - Source pages add `raw: raw/<path>` and `raw_hash: sha256:<12 hex>` (from `python3 scripts/wiki_lint.py --hash <path>`). For a multi-file source, give both as lists in the same order.
  - Meeting source pages add `series:`: a kebab-case series name, or `none` for a one-off. `/ingest` sets it, and `/brief` finds a series by it.
- **Traceability**: cite a source page inline for every non-obvious claim, e.g. `… moved to BigQuery ([[2026-02-03-arch-review]])`. A human answer cited inline as `(confirmed by <who>, YYYY-MM-DD)` also satisfies this rule. The `refactor` log entry records it.
- **Contradictions**: update the claim to the best current understanding and keep the history visible:
  ```markdown
  > [!warning] Contradiction
  > [[2026-01-15-kickoff]] said X; [[2026-03-02-steerco]] says Y. Treating Y as current.
  ```
- **Uncertainty**: put anything unconfirmed under `## Open questions` on the relevant page. On later ingests, strike through or remove the resolved ones and cite the source.
  - One open item per top-level bullet. Write no placeholder bullets ("None new."): leave the section empty when nothing is open.
  - `open_questions:` holds the count of open items. `python3 scripts/wiki_lint.py --fix-counts` sets it. Never edit it by hand, and don't bump `updated:` for it.
- **`updated:`**: bump it on every substantive edit.
- **No secrets**: never write credentials, tokens, connection strings or unneeded personal data. Summarize around them.
- Write tersely: facts, decisions and reasons.

## Writing style

Minto's Pyramid Principle sets the structure of every page you write. ASD-STE100 Simplified Technical English governs the sentences.

**Structure (Minto Pyramid)**
- **Answer first.** Open every page and section with its main point: what it says, decides or concludes. Then give the support.
- **SCQ for context.** On decision pages and analyses, give context as Situation, Complication, then the implied Question, after the Answer.
- **Pyramid grouping.** A parent bullet summarises its children. Siblings don't overlap and together cover the parent.
- **Logical order.** Order siblings by time, by structure (e.g. architecture layers) or by importance.
- **Numbers in outcomes.** Consequences, Deliverables, Outcome and results carry a number. If the source gives none, add an open question.

**Sentences (ASD-STE100)**
- **Length.** One idea per sentence. At most 20 words in procedures and 25 in descriptions.
- **Paragraphs.** At most 6 sentences, topic sentence first.
- **Voice.** Active, naming the actor ("Ravi moved the job", not "the job was moved").
- **Procedures.** Imperative, one action per step.
- **Terms.** One word per meaning, everywhere. A page name is the term for its concept: link it, don't use a synonym.
- **Grammar.** Simple tenses, with articles. Avoid unclear -ing forms, phrasal verbs and strings of more than three nouns.
- **Word choice.** Specific: "40 min → 6 min", not "significantly improved".
- **Exempt.** Quotes (`> …`, `**Quote:**`) and `raw/` keep their wording.

`python3 scripts/wiki_lint.py --style` flags long sentences and vague words as warnings.

## index.md and log.md

**`index.md`** has the sections Overview, Sources, Phases, Topics, Entities, Decisions, Analyses, in this order. One line per page. Non-source lines end with `(N sources)`, where N is the length of the page's `sources:` list. The overview line has no count:
```markdown
- [[2026-01-15-kickoff]] — kickoff: scope, team, first milestones (meeting; Jan 2026)
- [[acme-data-platform]] — client GCP platform; ingestion + dbt; live (4 sources)
```

**Reading the index.** The index grows by one line per page, so read only what you need. Run `python3 scripts/wiki_lint.py --index` first. It gives each section's line range and a read mode.
- **`full`** (up to 100 entries): read the whole `index.md`.
- **`sections`**: read only the sections that the command names, with Read and the line range. Before you edit a section, read it.

**`log.md`** entries start with `## [YYYY-MM-DD] <op> | <title>`, then list the pages created and updated, plus anything notable. Append only. Last entries: `grep "^## \[" wiki/log.md | tail -5`.
Ops: `init` (first entry), `ingest`, `skip` (the human's call: give the reason and add the path to `scripts/ingest-skip.txt`), `refactor` (no new source), `query` (answer filed in `analyses/`), `lint`, `schema` (`CLAUDE.md`, commands or templates changed).

## TODOs

`/ingest` adds the owner's open actions as cards on `Progress Board.md`. `.claude/commands/ingest.md` holds the formats and dedupe rules.
- The owner is `git config user.name`. Ask if it's unset, or if the owner of an action is unclear.
- Tags: none (the owner's action), `#follow-up` (someone owes the owner), `#ask` (the owner needs an answer), `#suggested` (implied work, goes to Triage).
- Append only: add cards and source links in `## Triage` and `## TODO`, nowhere else.
- Never edit, move, tick or delete a card. One exception: on a source page rename or merge, `/refactor` rewrites the card's link target.

## Workflows

Each command in `.claude/commands/` holds the steps. Read it before you start, also when the human asks in plain words.
- `/ingest`: summarize raw sources, re-ingest changed files, add TODO cards.
- `/query`: answer from the wiki with citations.
- `/lint`: structural and semantic health check.
- `/refactor`: apply answers, corrections, renames and merges without a new source.
- `/status [days]`: digest of the log, open questions, cards, stale pages and pending files.
- `/triage`: walk the Triage cards with the human. Claude edits details blocks only, never cards.
- `/brief [subject]`: before a meeting, report where things were left off. Read-only.

## Session start
For a non-trivial request:
1. Skim `wiki/index.md` (see **Reading the index**) and the last 5 `log.md` entries.
2. Check `python3 scripts/wiki_lint.py --pending` when the human mentions new material.
