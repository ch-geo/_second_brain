<%*
const types = {
  "Meeting":  { folder: "raw/meetings",  tpl: "[[Meeting Template]]" },
  "Standup":  { folder: "raw/meetings",  tpl: "[[Standup Template]]", title: "standup" },
  "Note":     { folder: "raw/notes",     tpl: "[[Note Template]]" },
  "Resource": { folder: "raw/resources", tpl: "[[Resource Template]]" },
};
const type = await tp.system.suggester(Object.keys(types), Object.keys(types), false, "Note type");
let title = type && (types[type].title ?? await tp.system.prompt("Title"));
if (title) {
  title = title.trim().replace(/[\\/:*?"<>|#^\[\]]/g, "-");
  await tp.file.move(`${types[type].folder}/${tp.date.now("YYYY-MM-DD")}-${title}`);
  // tp.file.title is captured before the move, so pass the title via a placeholder
  tR += (await tp.file.include(types[type].tpl)).replaceAll("{{title}}", title);
}
-%>
