---
description: Answer a question from the wiki, with citations
argument-hint: <question>
---
Answer this question from the project wiki. Follow the conventions in `CLAUDE.md` and the steps below.

$ARGUMENTS

1. Read `wiki/index.md` and pick the candidate pages.
2. For broader recall, run `qmd query "<question>" -c <collection>` with the collection in `.claude/project.md`. If qmd isn't set up, fall back to `grep -ril "<term>" wiki/`.
3. Read the relevant pages. Use `raw/` only when the wiki falls short, and say which gap that exposed.
4. Answer with `[[page]]` citations, in whatever format fits: prose, a table, a Mermaid diagram or Marp slides. Mark anything that rests on open questions or stale pages as unconfirmed.
5. If the answer has lasting value, offer to file it as `wiki/analyses/<slug>.md` (template `_templates/wiki/analysis.md`). If I agree, link it from the related pages, add it to the index and append `## [YYYY-MM-DD] query | <question>` to the log.
