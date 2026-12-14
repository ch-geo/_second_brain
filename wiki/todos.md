# TODOs

Live view of the open cards on [[Progress Board]], which `/ingest` maintains (see **TODOs** in `.claude/commands/ingest.md`). To close a card, drag it to Done on the board. The card then drops off this page. Don't edit this page.

## This week
Kanban stores dates as `@{YYYY-MM-DD}` in the card text, so these queries pull the date out with a regex.

### Overdue or due within 7 days
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(text, "@{")
  AND date(regexreplace(text, "^.*@[{]([0-9-]+)[}].*$", "$1")) <= date(today) + dur(7 days)
SORT date(regexreplace(text, "^.*@[{]([0-9-]+)[}].*$", "$1")) ASC
```

### Waiting on others
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#follow-up")
```

### Needs triage
```dataview
TASK FROM "Progress Board"
WHERE !completed AND meta(section).subpath = "Triage"
```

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

### Questions to get answered
```dataview
TASK FROM "Progress Board"
WHERE !completed AND contains(tags, "#ask")
```

