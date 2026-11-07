# TODOs

Live view of the open cards on [[Progress Board]], which is maintained by `/ingest` (see **TODOs** in `CLAUDE.md`). Drag a card to Done or tick it on the board and it drops off this page. Don't edit this page.

## By source
```dataview
TASK FROM "Progress Board"
WHERE !completed
GROUP BY choice(length(outlinks) > 0, link(meta(outlinks[0]).path), "No source") AS Source
```

## By type
### Mine
```dataview
TASK FROM "Progress Board"
WHERE !completed AND !contains(tags, "#follow-up") AND !contains(tags, "#ask") AND !contains(tags, "#suggested")
```

### Follow-ups
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#follow-up")
```

### Questions to get answered
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#ask")
```

### Suggested (triage)
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#suggested")
```
