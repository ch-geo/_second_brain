# Log

Append-only timeline of wiki operations. Entry format: `## [YYYY-MM-DD] <op> | <title>`, where op is init, ingest, skip, refactor, query, lint or schema (see CLAUDE.md).

## [2026-11-02] init | Wiki scaffolded from template
- Created index.md, log.md, overview.md

## [2026-11-07] schema | Ingest-driven TODOs on Kanban board
- Ingest now appends TODO cards (`#todo`, `#todo/follow-up`, `#todo/open-question`, `#todo/suggested`) to the `## TODO` lane of `Progress Board.md`. Other lanes stay human-only.
- Changed: CLAUDE.md (TODOs rules, ingest steps 6–9), .claude/commands/ingest.md, _templates/wiki/source.md, scripts/wiki_lint.py (`todos` special page, board link check), README.md
- Created: wiki/todos.md (Dataview view of open cards)

## [2026-11-07] schema | Lighter TODO cards and auto-complete Done lane
- Tags renamed: plain actions are untagged, plus `#follow-up`, `#ask` and `#suggested` (replacing the `#todo/*` tags). Source links are aliased (`[[page|label]]`).
- `Progress Board.md`: the Done lane is marked `**Complete**`, so dragging a card there ticks it. Checkboxes are hidden, tags and dates moved to the footer, dates are relative and colour-coded, and Done is collapsed.
- Changed: CLAUDE.md, .claude/commands/ingest.md, _templates/wiki/source.md, wiki/todos.md, README.md

## [2026-11-07] schema | TODO details popups and card styling
- Each TODO now has a details block on its source page (`- TODO: … ^todo-<slug>`, with Why / Done when / From / Related sub-bullets). The board card links to it via `[[page#^todo-<slug>|label]]`, and hovering over the link shows the block in a popup (page preview for Kanban no longer needs ⌘).
- Added the CSS snippet `.obsidian/snippets/kanban-cards.css` (roomier cards, quiet lanes and links, pill tags) and enabled it in `appearance.json`.
- `wiki_lint.py` now checks that board block links (`#^id`) point at an existing block. Dedupe now includes the Archive section.
- Changed: CLAUDE.md, .claude/commands/ingest.md, _templates/wiki/source.md, wiki/todos.md (group by source file), README.md, scripts/wiki_lint.py

## [2026-11-07] schema | Path-qualified board links; tag click filters the board
- Bare board links like `[[2026-11-05-x#^todo-y]]` resolved to the raw meeting file of the same name, so the popup said "Unable to find". Board cards now link with the full path, `[[wiki/sources/<page>#^todo-<slug>|label]]`. `wiki_lint.py` flags bare links and points to the fix.
- Board setting `tag-action: kanban`: clicking a tag now filters the board instead of opening global search.
- Changed: CLAUDE.md, .claude/commands/ingest.md, scripts/wiki_lint.py, Progress Board.md (settings only)

## [2026-11-07] schema | Triage lane, why line on cards, weekly digest
- Board lanes are now Triage → TODO → Doing → Done ("In Review" dropped, "In Progress" renamed to Doing). The agent appends `#suggested` cards to Triage and all others to TODO.
- Cards carry a second line, `<br>*why*`, which the CSS snippet shows as a grey caption. `#suggested` cards get a dashed border.
- `wiki/todos.md` now starts with a This week digest: overdue or due within 7 days, waiting on others, needs triage.
- Changed: CLAUDE.md, .claude/commands/ingest.md, README.md, wiki/todos.md, .obsidian/snippets/kanban-cards.css, Progress Board.md (lanes only)

## [2026-11-07] schema | Rename Doing to In Progress; drop the why line
- Renamed the board lane Doing back to In Progress.
- Removed the `<br>*why*` caption from cards because it made the board look heavy. The why stays in the details block and shows in the hover popup.
- Changed: CLAUDE.md, .claude/commands/ingest.md, README.md, .obsidian/snippets/kanban-cards.css, Progress Board.md (lane name)

## [2026-11-07] schema | Remove global work KB and /promote
- Removed `/promote` (`.claude/commands/promote.md`), the Promote workflow, the `promote` log op and the global KB pointer from CLAUDE.md
- Dropped the `/promote` suggestion from `/ingest` and the README rows

## [2026-12-07] schema | Writing style: Minto Pyramid + ASD-STE100
- Added `## Writing style` to CLAUDE.md. Minto sets the structure: answer first, SCQ context, pyramid grouping, logical order, numbers in outcomes. ASD-STE100 governs sentences: ≤20/25 words, active voice, one term per meaning, specific words. Quotes and `raw/` are exempt.
- Templates: `decision.md` puts Decision before Context (now Situation / Complication / Question); `phase.md` gains `## Outcome` at the top; `source.md` Summary leads with the main point.
- `wiki_lint.py --style` warns on sentences over 25 words and on vague words in sentences with no number. `/lint` runs it; `/ingest` and `/refactor` apply the style to pages they touch.
- Existing pages are not rewritten; they adopt the style as they are edited.
- Changed: CLAUDE.md, .claude/commands/{ingest,lint,refactor}.md, _templates/wiki/{decision,phase,source}.md, scripts/wiki_lint.py, README.md

## [2026-12-14] schema | Refresh the qmd index after ingest and refactor
- Only `scripts/setup-qmd.sh` ran `qmd embed`, so `/query` missed new pages. Ingest and refactor now run `qmd update && qmd embed -c <collection>` before the lint step. They skip it when qmd isn't installed.
- `.claude/settings.json` allows `qmd update` and `qmd embed` without a prompt.
- Changed: CLAUDE.md, .claude/commands/{ingest,refactor}.md, .claude/settings.json

## [2026-12-14] schema | Rewrite board links on a source page rename or merge
- Board cards link to `[[wiki/sources/<page>#^todo-…|…]]`, and `/refactor` rewrote links only in `wiki/`. A rename or merge broke those card links.
- One narrow exception to "never edit a card": on a rename or merge of a source page, refactor rewrites the page path in the card links. It keeps the anchor and the label, and changes nothing else.
- Changed: CLAUDE.md, .claude/commands/refactor.md

## [2026-12-14] schema | Re-ingest changed raw files
- Source pages store `raw_hash:`, the output of `wiki_lint.py --hash`. `--pending` marks a raw file `(changed)` when its hash differs.
- Re-ingest updates the existing source page. It adds an "Updated on re-ingest" note, refreshes `raw_hash:` and propagates the changes like a normal ingest. It keeps existing `^todo-` IDs.
- Changed: CLAUDE.md (frontmatter spec, ingest steps 1 and 4, Re-ingest), .claude/commands/ingest.md, _templates/wiki/source.md, README.md (Daily use)

## [2026-12-14] schema | Status values and type-specific fields
- CLAUDE.md now lists the `status:` values per type: entity active|inactive, phase planned|active|done, decision proposed|accepted|superseded (plus `superseded_by:`), overview active|closed. The linter enforces them.
- CLAUDE.md now names the type-specific fields (decision `date:`, phase `start:`/`end:`, analysis `question:`, overview `client:`/`role:`/`start:`/`end:`) and points to the templates.
- Changed: CLAUDE.md

## [2026-12-14] schema | Valid YAML in the page templates
- `tags: [person | team | …]` and `status: a | b | c` parsed as literal strings. Each template now has one valid default, and a YAML comment lists the options.
- `decision.md` has a commented `superseded_by:` line for superseded decisions.
- Changed: _templates/wiki/{entity,decision,phase}.md

## [2026-12-14] schema | Source template TODO block matches the spec
- The details block in `_templates/wiki/source.md` now has the same fields as the CLAUDE.md example, including `**Related:**`.
- CLAUDE.md now says where the tag goes: after the title and before the date, on the card and on the details line. The card spec has a tagged example.
- Changed: CLAUDE.md, _templates/wiki/source.md

## [2026-11-07] schema | #todo details blocks and the todo-blocks CSS snippet
- Backfilled on 2026-12-14: commit 2d3e94f made this change on 2026-11-07 without a log entry.
- Details blocks on source pages start with `- #todo` instead of `- TODO:`. They stay plain bullets, so the board keeps the only checkbox.
- Added the CSS snippet `.obsidian/snippets/todo-blocks.css`. It shows `#todo` as a pill and indents the Why / Done when / From lines. `appearance.json` enables it.
- Changed: CLAUDE.md, .claude/commands/ingest.md, _templates/wiki/source.md, README.md, .obsidian/snippets/todo-blocks.css, .obsidian/appearance.json

## [2026-12-14] schema | Rules for page type, multi-file sources and confirmations
- **Page type**: entity = a named thing you can point at; topic = an idea, pattern or recurring theme; decision = a choice between alternatives, with a reason. Claude creates a page at the 2nd mention or the 1st decision. Until then, the point stays a bullet on the source page.
- **Multi-file sources**: raw files that record one event share one source page.
- **Traceability**: a human answer, cited inline as "(confirmed by <who>, YYYY-MM-DD)", satisfies the rule. The `refactor` log entry records it.
- Changed: CLAUDE.md (Page conventions), .claude/commands/{ingest,refactor}.md

## [2026-12-14] schema | Ask the human when an action has no clear owner
- Recorded meetings have transcripts without speaker labels, so the owner of an action can be unclear. Ingest now lists those actions in the takeaways step and asks the human who owns each one. It adds their cards only after the answer and does not default to `#suggested`.
- Batch mode holds these cards and asks at the end of the batch.
- Changed: CLAUDE.md (Ingest step 3, TODOs), .claude/commands/ingest.md

## [2026-12-14] schema | Shorten CLAUDE.md; command files hold the steps
- CLAUDE.md: 16,477 → 7,794 bytes. It keeps the layers, page conventions, frontmatter spec, writing style, the index and log formats, a TODOs summary, one pointer line per command and session start.
- Moved to `.claude/commands/ingest.md`: the full TODOs rules (owner, tags, never-a-card list, details block, card, dedupe, board rules, "Looks done"), the re-ingest steps, "a source touches 5–15 pages" and "extract TODOs without a steer".
- Removed from CLAUDE.md: the Ingest, Query, Lint and Refactor step lists. Each command file already held them.
- Fixed the pointers to the moved sections in the commands, README.md (TODOs) and wiki/todos.md.
- Changed: CLAUDE.md, .claude/commands/{ingest,query,lint,refactor}.md, README.md, wiki/todos.md

## [2026-12-14] schema | Add /status
- `/status [days=7]` gives a digest in chat: log entries in the period, pages created and updated, open questions added and resolved, open cards by lane and tag, stale pages and pending raw files. It is read-only and offers to file the digest as an analysis.
- Changed: CLAUDE.md (Workflows), README.md (Layout, Daily use)
- Created: .claude/commands/status.md

## [2026-12-14] schema | Add /triage
- `/triage` walks the Triage cards one at a time. It shows each card and its details block, and the human says accept, reject or edit.
- Claude never moves, ticks, edits or deletes a card. It tells the human what to do on the board. It updates the details block on accept (removes `#suggested`) and on edit, and keeps the `^todo-` ID.
- Reject means archive, so ingest dedupes against the card later.
- Changed: CLAUDE.md (Workflows), README.md (Layout, Daily use)
- Created: .claude/commands/triage.md

## [2026-12-14] schema | Add /brief
- `/brief <meeting series | entity | topic>` reports where things were left off before a meeting. Without an argument, it uses the most recent meeting series.
- It reports the last meeting, the decisions since, open actions and cards (owner and lane), open questions, changes in other sources since the last meeting, related pending raw files and a suggested agenda.
- It is read-only. On request, it files the brief as an analysis and logs it as `query`.
- Changed: CLAUDE.md (Workflows), README.md (Layout, Daily use)
- Created: .claude/commands/brief.md

## [2026-12-14] schema | Add the meeting series field
- Meeting source pages carry `series:`: a kebab-case series name, or `none` for a one-off. `/brief` finds a series by this field, not by the source page slug.
- `/ingest` sets the series from the first signal that applies: the raw note, a calendar recurrence ID, the title, then attendees and cadence. It confirms an inferred series with the human.
- The Meeting template asks for the series. The Standup template sets `series: standup`, which replaces `meeting: standup`.
- The linter warns on a meeting without `series:` and on near-duplicate series names. `--series` lists the series, and `--series <name>` lists the pages of one series.
- `/refactor` renames, merges and backfills series.
- Changed: CLAUDE.md, .claude/commands/{ingest,brief,refactor}.md, _templates/wiki/source.md, _templates/Meeting Template.md, _templates/Standup Template.md, scripts/wiki_lint.py, tests/test_wiki_lint.py, README.md

## [2026-12-14] schema | Read the index by section on a large wiki
- The index grows by one line per page. Above 100 entries, the commands read only the sections they need. Up to 100 entries, they read the whole index.
- `wiki_lint.py --index` gives each section's line range and entry count, and the read mode: `full` or `sections`.
- `/query` searches with qmd first in mode `sections`. `/brief` reads only Entities and Topics. `/ingest` reads Phases, Topics, Entities and Decisions, and only the last 5 log entries. `/refactor` reads the sections of the page types involved.
- Changed: CLAUDE.md, .claude/commands/{query,brief,ingest,refactor}.md, scripts/wiki_lint.py, tests/test_wiki_lint.py, README.md

## [2026-12-15] schema | Make the vault browsable in Obsidian: aliases, Properties, backlinks
- Every page except index, log and todos needs 1+ `aliases:`. Quick Switcher and link autocomplete find a page by its plain name.
- `wiki_lint.py` errors on a missing or empty `aliases:`, on an alias with `| # [ ] ^`, and on an alias that names another page.
- Obsidian turns on the Properties core plugin and shows backlinks at the bottom of each note. `sync-template.sh` now syncs `.obsidian/core-plugins.json` and `.obsidian/backlink.json`.
- After a sync, run `/lint` to backfill the aliases. The pre-commit hook blocks the commit until then.
- Changed: CLAUDE.md, .claude/commands/{ingest,lint}.md, _templates/wiki/*.md, scripts/{wiki_lint.py,sync-template.sh}, tests/test_wiki_lint.py, .obsidian/{core-plugins,backlink}.json, README.md, wiki/overview.md

## [2026-12-15] schema | Add Home.md with Bases views
- `Home.md` is the human's start page. `wiki/index.md` stays Claude's. It embeds 5 views from `_bases/home.base`: recently updated, sources by series, stale pages (active, 90 days, same as lint), decisions and phases.
- `Home.md` and `_bases/` are synced schema files. Claude never edits them during ingest.
- The template's `overview.md` embeds the Bases views instead of 2 Dataview tables. Dataview stays only for `todos.md`.
- Changed: CLAUDE.md, README.md, scripts/sync-template.sh, tests/test_wiki_lint.py, wiki/overview.md. New: Home.md, _bases/home.base

## [2026-12-15] schema | Close the tag vocabulary, add kind:, make topic pages live hubs
- Tags are `<namespace>/<value>` with the namespaces `client`, `tech`, `theme` and `process`. `.claude/tags.md` lists the allowed tags per project. Claude adds a tag when 2+ pages need it and names it in the log.
- `kind:` is required on entity pages (person | team | org | client | system | tool | repo) and topic pages (pattern | lesson | concept), and is an error elsewhere.
- Topic pages have a `## Related` Base view of the pages that share a tag. `Home.md` gets Engagements, Patterns and Lessons views.
- `wiki_lint.py` errors on unlisted tags, a missing tag list and a missing or wrong `kind:`. It warns on unused tags and on topics without the Related view.
- `sync-template.sh` adds the starter `.claude/tags.md` when a project has none.
- Changed: CLAUDE.md, README.md, .claude/commands/{ingest,lint,refactor}.md, _templates/wiki/*.md, _bases/home.base, Home.md, scripts/{wiki_lint.py,sync-template.sh}, tests/test_wiki_lint.py. New: .claude/tags.md

## [2026-12-15] schema | Count open questions in the frontmatter
- Every page with an `## Open questions` section has `open_questions: N`: the top-level bullets that are not empty and not struck through.
- `wiki_lint.py --fix-counts` sets the field and never bumps `updated:`. It is the only lint mode that writes. Plain lint errors on a missing or wrong count.
- The Stop hook and `/ingest`, `/refactor`, `/triage` and `/lint` run `--fix-counts` before the lint. No placeholder bullets in Open questions.
- `Home.md` gets an Open questions view, most open items first.
- Changed: CLAUDE.md, README.md, .claude/commands/{ingest,lint,refactor,triage}.md, .claude/hooks/lint_on_stop.py, _templates/wiki/{analysis,entity,phase,source,topic}.md, _bases/home.base, Home.md, scripts/wiki_lint.py, tests/test_wiki_lint.py, wiki/overview.md
