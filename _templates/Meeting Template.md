---
kind: meeting
series: <%*
// Pick the meeting series. The list holds the series on the wiki source pages.
const names = [...new Set(app.vault.getMarkdownFiles()
  .filter(f => f.path.startsWith("wiki/sources/"))
  .map(f => app.metadataCache.getFileCache(f)?.frontmatter?.series)
  .filter(s => s && s !== "none"))].sort();
let series = await tp.system.suggester(
  [...names, "+ New series", "One-off meeting"], [...names, "new", "none"], false, "Meeting series");
if (series === "new") {
  const name = await tp.system.prompt("New series name, e.g. arch review");
  series = (name || "").toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
}
tR += series || "";
%>
date: <% tp.date.now("YYYY-MM-DD") %>
attendees: []
---
# 🗓️ Meeting - {{title}}

## 🧭 Agenda
- 

## 🗒️ Notes
- <% tp.file.cursor() %>

## ✅ Decisions
- 

## ✅ Action Items
- [ ] 
