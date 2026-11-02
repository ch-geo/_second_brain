---
description: Health-check the wiki (structure + semantics)
argument-hint: [--stale-days N]
---
Run a wiki health check, following the **Lint** workflow in `CLAUDE.md`.

1. Run `python3 scripts/wiki_lint.py $ARGUMENTS`.
2. Fix the mechanical errors directly: broken links, index drift, frontmatter. Add links to orphan pages from the pages they belong with.
3. Do a semantic pass over the wiki. Look for:
   - contradictions between pages
   - claims that newer sources supersede
   - concepts mentioned on several pages that have no page of their own
   - missing cross-links
   - open questions that a later source already answers
   - stale pages
   - gaps a web search could fill
4. Report two lists: **Fixed** and **Proposed**, the latter needing my call. Then add 3–5 suggested next questions or sources to look for.
5. Append `## [YYYY-MM-DD] lint | <one-line summary>` to `wiki/log.md`.
