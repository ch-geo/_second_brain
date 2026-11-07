# TODOs

Live view of the open cards on [[Progress Board]], which is maintained by `/ingest` (see **TODOs** in `CLAUDE.md`). Tick or move a card on the board and this page updates. Don't edit this page.

## By source
```dataview
TASK FROM "Progress Board"
WHERE !completed AND any(tags, (t) => startswith(t, "#todo"))
GROUP BY choice(length(outlinks) > 0, outlinks[0], "No source") AS Source
```

## By type
### Mine
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#todo")
```

### Follow-ups
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#todo/follow-up")
```

### Open questions to get answered
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#todo/open-question")
```

### Suggested (triage)
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#todo/suggested")
```
