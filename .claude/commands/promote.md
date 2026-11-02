---
description: Promote durable lessons to the global work KB
argument-hint: [topic]
---
Promote cross-project knowledge from this wiki into the global work KB, following the **Promote** workflow in `CLAUDE.md`.

Focus: $ARGUMENTS (if empty, scan the whole wiki)

1. Find candidates in `wiki/topics/`, `wiki/decisions/`, `wiki/analyses/` and `wiki/overview.md`. A good candidate is a reusable pattern, a lesson learned, a decision whose rationale applies beyond this project, or an engagement status change.
2. To avoid duplicates, check what the global KB already has: `qmd query "<candidate>" -c work-knowledge-base`, or grep `~/Documents/Projects/.memory/wiki/`.
3. Draft each candidate as a self-contained markdown note:
   - Path: `~/Documents/Projects/.memory/raw/notes/YYYY-MM-DD-{{PROJECT}}-<slug>.md`
   - Content: context, the lesson or decision, why it matters, and a pointer back to this project's wiki page.
   - Include no secrets and no client detail that isn't needed.
4. **Show me every draft (path + content) and wait for explicit confirmation.** Don't write any file outside this repo before then.
5. Write only the notes I approve. Append `## [YYYY-MM-DD] promote | <titles>` to `wiki/log.md`, listing the files written.

Never edit the global KB's `wiki/` directly. Its own ingest picks the notes up from `raw/notes/`.
