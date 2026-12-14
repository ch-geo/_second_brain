---
type: topic
created: {{date}}
updated: {{date}}
sources: []
tags: []         # namespaced, from .claude/tags.md: client/, tech/, theme/, process/
aliases: []      # 1+ plain names for Quick Switcher, unique across the wiki
kind:            # pattern | lesson | concept
open_questions: 0
---
# {{title}}

## Summary
Brief explanation of the concept and how it shows up in this project.

## Details
- 

## Lessons / patterns
- 

## Related
```base
filters:
  and:
    - file.inFolder("wiki")
    - file.path != this.file.path
    - file.tags.containsAny(this.file.tags)
views:
  - type: table
    name: Pages that share a tag
    order:
      - file.name
      - kind
      - type
      - updated
    sort:
      - property: updated
        direction: DESC
```

## Open questions
- 
