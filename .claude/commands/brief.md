---
description: Brief me before a meeting on where things were left off
argument-hint: <meeting series | entity | topic> (blank: the most recent meeting series)
---
Brief me before a meeting: where we left off, what is still open and what changed since. Follow the conventions in `CLAUDE.md` and the steps below. This command is read-only.

Subject: $ARGUMENTS

1. Find the subject. Run `python3 scripts/wiki_lint.py --series` to list the meeting series, newest last meeting first.
   - **Blank:** take the first series in that list.
   - **A meeting series:** the argument matches a series name. The match ignores case, `-` and spaces, e.g. "arch review" → `arch-review`.
   - **An entity or topic:** otherwise, the argument matches a page name in the Entities or Topics section of `wiki/index.md`, or `qmd query` finds one. In index read mode `sections`, read only those two sections (see **Reading the index** in `CLAUDE.md`).
   - If more than one subject matches, list the candidates and ask me.
   - If a meeting source page has no `series:`, the linter warns about it. Tell me, and suggest `/refactor` to set it.
2. Find the related source pages, sorted by date:
   - **Series:** the pages that `python3 scripts/wiki_lint.py --series <name>` lists.
   - **Entity or topic:** the pages in its `sources:`, plus the source pages that link to it (`grep -rl "\[\[<name>" wiki/sources/`).
   - The **last meeting** is the newest related meeting source page. Its date is the **cut-off**.
3. Collect, with a `[[page]]` citation for each item:
   - **Last meeting:** title, date and its main point in 1–2 sentences.
   - **Decisions:** decision pages linked from the related sources, with `date:` on or after the previous meeting of the series. Give the status of each, and flag `proposed` ones.
   - **Open actions:** the details blocks on the related source pages. Find each card on `Progress Board.md` and give its lane. Leave out cards in Done or Archive. For actions of other people with no card, give the owner and "not on the board".
   - **Open questions:** from the related source pages and from the entity, topic and decision pages that they link.
   - **Changes since the cut-off:** other source pages dated after the cut-off that link to the same entities, topics or decisions. Flag contradictions with the last meeting.
   - **Not yet in the wiki:** pending raw files from `python3 scripts/wiki_lint.py --pending` that look related. Suggest `/ingest` before the meeting.
4. Reply in chat with this layout:
   - **Where we left off:** 2–3 sentences, answer first.
   - **Since the last meeting:** decisions, then changes in other sources.
   - **Open:** actions and cards (owner, lane, due date), then open questions.
   - **Suggested agenda:** 3–6 items in this order: overdue or blocked actions, decisions to make, open questions, new information.
5. Mark items that rest on stale pages or open questions as unconfirmed.

Never write to the wiki or the board unless I ask. To keep a brief on my request, file it as `wiki/analyses/brief-<subject>-YYYY-MM-DD.md` (template `_templates/wiki/analysis.md`). Add it to the index and append `## [YYYY-MM-DD] query | Brief: <subject>` to the log.
