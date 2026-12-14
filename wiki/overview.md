---
type: overview
created: 2026-11-02
updated: 2026-11-02
sources: []
tags: []
aliases: ["Project overview"]
status: active
client:
role:
start: 
end: 
---
# Overview

## Goal
- Objective:
- Deliverables:

## Scope
- In:
- Out:

## Status
Not started. No sources ingested yet.

## Timeline
See phases: (none yet)

## Key people & systems
- 

## Risks

## Open questions
- 

## Recently updated
```dataview
TABLE type, updated
FROM "wiki"
WHERE file.name != "index" AND file.name != "log"
SORT updated DESC
LIMIT 10
```

## Decisions
```dataview
TABLE status, updated
FROM "wiki/decisions"
SORT updated DESC
```
