# Tags

The closed tag vocabulary of this project. `wiki_lint.py` rejects any page tag that is not listed here.
- One `## <namespace>` heading per namespace: `client`, `tech`, `theme` or `process`. Pages use the tag as `<namespace>/<value>`, e.g. `tech/gcp`.
- One `- <value> — <meaning>` line per tag. Values are kebab-case.
- Claude adds a value only when 2+ pages need it, and names it in the ingest summary and the log. The sync never overwrites this file.
- The kind of a page (person, pattern, …) goes in `kind:`, never in a tag.

## client

## tech

## theme

## process
