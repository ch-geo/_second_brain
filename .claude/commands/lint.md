---
description: Health-check the wiki (structure + semantics)
argument-hint: [--stale-days N]
---
Run a wiki health check. Follow the conventions in `CLAUDE.md` and the steps below.

1. Run `python3 scripts/wiki_lint.py --fix-counts`, then `python3 scripts/wiki_lint.py --style $ARGUMENTS`.
2. Fix the mechanical errors directly: broken links, index drift, frontmatter, missing or colliding `aliases:` (see **Aliases** in `CLAUDE.md`), missing `kind:`, tags not in `.claude/tags.md` (map each to a listed tag, or add it under the 2+ pages rule; see **Tags**) and topic pages without the `## Related` Base view. After a template sync, this step backfills these fields on every page. Ask me before you prune an unused tag from `.claude/tags.md`. Remove placeholder bullets from `## Open questions` sections ("None new.", pointers to other pages), then run `--fix-counts` again. Add links to orphan pages from the pages they belong with.
3. Do a semantic pass over the wiki. Look for:
   - contradictions between pages
   - claims that newer sources supersede
   - concepts mentioned on several pages that have no page of their own
   - missing cross-links
   - open questions that a later source already answers
   - stale pages
   - gaps a web search could fill
   - **Writing style** breaks (see `CLAUDE.md`): pages that don't open with their main point, outcomes without numbers, synonyms for an existing page name. Treat the `--style` warnings as candidates, not verdicts; rewrite in place only where the meaning stays the same.
4. Report two lists: **Fixed** and **Proposed**, the latter needing my call. Then add 3–5 suggested next questions or sources to look for.
5. Append `## [YYYY-MM-DD] lint | <one-line summary>` to `wiki/log.md`.
