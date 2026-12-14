---
description: Answer a question from the wiki, with citations
argument-hint: <question>
---
Answer this question from the project wiki. Follow the conventions in `CLAUDE.md` and the steps below.

$ARGUMENTS

1. Run `python3 scripts/wiki_lint.py --index` to get the read mode of the index.
2. Find the candidate pages. The qmd collection is in `.claude/project.md`.
   - **Read mode `full`:** read `wiki/index.md` and pick the candidates. For broader recall, also run `qmd query "<question>" -c <collection>`.
   - **Read mode `sections`:** run `qmd query "<question>" -c <collection>` first, and take its top results. Then read only the index sections that fit the question, for example Decisions for a "why" question. Read the whole index only when qmd finds nothing relevant.
   - If qmd isn't set up, read the index as in mode `full` and use `grep -ril "<term>" wiki/`.
3. Read the relevant pages. Use `raw/` only when the wiki falls short, and say which gap that exposed.
4. Answer with `[[page]]` citations, in whatever format fits: prose, a table, a Mermaid diagram or Marp slides. Mark anything that rests on open questions or stale pages as unconfirmed.
5. If the answer has lasting value, offer to file it as `wiki/analyses/<slug>.md` (template `_templates/wiki/analysis.md`). If I agree, link it from the related pages, add it to the Analyses section of the index and append `## [YYYY-MM-DD] query | <question>` to the log.
