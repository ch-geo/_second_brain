"""Fixture tests for scripts/wiki_lint.py.

Each test builds a small wiki repo in a temporary folder and runs the linter on it with --root.
Run them with: python3 -m unittest discover -s tests
"""
import datetime as dt
import hashlib
import itertools
import re
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LINTER = REPO / "scripts" / "wiki_lint.py"
TODAY = dt.date.today().isoformat()
TAGS = "# Tags\n\n## client\n\n## tech\n{tech}\n## theme\n\n## process\n"
RELATED = "\n## Related\n```base\nviews:\n  - type: table\n    name: Related\n```\n"
ALIAS_IDS = itertools.count(1)  # Default aliases must be unique across a fixture wiki.

INDEX = """# Index

## Overview
- [[overview]] — project synthesis

## Sources
{sources}
## Phases

## Topics
{topics}
## Entities
{entities}
## Decisions
{decisions}
## Analyses
"""

BOARD = """---

kanban-plugin: board

---

## Triage

{triage}

## TODO

{todo}

## In Progress



## Done

**Complete**
{done}

%% kanban:settings
```
{{"kanban-plugin":"board"}}
```
%%
"""


class Wiki:
    """A small wiki repo in a temporary folder. The default content lints with 0 errors and 0 warnings."""

    def __init__(self, root):
        self.root = Path(root)
        self.index = {"sources": [], "topics": [], "entities": [], "decisions": []}
        self.lanes = {"triage": [], "todo": [], "done": []}
        for folder in ("sources", "topics", "entities", "decisions", "phases", "analyses"):
            (self.root / "wiki" / folder).mkdir(parents=True)
        for folder in ("meetings", "notes", "assets"):
            (self.root / "raw" / folder).mkdir(parents=True)
        (self.root / "scripts").mkdir()
        self.write("wiki/log.md", "# Log\n")
        self.write(".claude/tags.md", TAGS.format(tech=""))
        self.write("wiki/todos.md", "# TODOs\n\nView of [[Progress Board]].\n")
        self.write("wiki/overview.md", self.frontmatter("overview", status="active") + "# Overview\n")

    def write(self, rel, text, encoding="utf-8"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding=encoding)
        return path

    @staticmethod
    def frontmatter(type_, sources=(), **extra):
        lines = [f"type: {type_}", f"created: {TODAY}", f"updated: {TODAY}"]
        lines.append("sources: [" + ", ".join(f'"[[{s}]]"' for s in sources) + "]")
        lines.append("tags: []")
        extra.setdefault("aliases", f'["Page {next(ALIAS_IDS)}"]')  # aliases=None leaves it out.
        extra.setdefault("kind", {"entity": "system", "topic": "concept"}.get(type_))  # kind=None leaves it out.
        lines += [f"{k}: {v}" for k, v in extra.items() if v is not None]
        return "---\n" + "\n".join(lines) + "\n---\n"

    def hash(self, raw):
        return "sha256:" + hashlib.sha256((self.root / raw).read_bytes()).hexdigest()[:12]

    def source(self, name, body="See [[overview]].\n", raw=None, raw_hash=None, index=True, **extra):
        """Add a source page and its raw files. raw is a path or a list. raw_hash=False leaves it out."""
        raws = [raw] if isinstance(raw, str) else raw or [f"raw/meetings/{name}.md"]
        for r in raws:
            if not (self.root / r).exists():
                self.write(r, "raw text\n")
        if raw_hash is None:
            raw_hash = [self.hash(r) for r in raws]
        block = lambda items: items[0] if len(items) == 1 else "".join(f"\n  - {i}" for i in items)
        extra["raw"] = block(raws)
        if raw_hash is not False:
            extra["raw_hash"] = block(raw_hash) if isinstance(raw_hash, list) else raw_hash
        self.write(f"wiki/sources/{name}.md", self.frontmatter("source", **extra) + f"# {name}\n" + body)
        if index:
            self.index["sources"].append(f"- [[{name}]] — summary (meeting; Dec 2026)")

    def page(self, name, type_="topic", sources=(), body="See [[overview]].\n", count=None, fm=None, index=True, related=True):
        """Add a non-source page. count overrides the '(N sources)' text on its index line."""
        folder = {"topic": "topics", "entity": "entities", "decision": "decisions"}.get(type_, "topics")
        if fm is None:
            extra = {"status": "active"} if type_ in ("entity", "phase", "overview") else {}
            if type_ == "decision":
                extra = {"status": "accepted"}
            fm = self.frontmatter(type_, sources, **extra)
        related = RELATED if type_ == "topic" and related else ""
        self.write(f"wiki/{folder}/{name}.md", fm + f"# {name}\n" + body + related)
        if index:
            n = len(sources) if count is None else count
            suffix = f" ({n} sources)" if n != "" else ""
            self.index[folder if folder in self.index else "topics"].append(f"- [[{name}]] — summary{suffix}")

    def card(self, lane, text):
        self.lanes[lane].append(text)

    def finish(self, index=None, board=None):
        self.write("wiki/index.md", index or INDEX.format(**{k: "\n".join(v) for k, v in self.index.items()}))
        self.write("Progress Board.md", board or BOARD.format(**{k: "\n".join(v) for k, v in self.lanes.items()}))

    def lint(self, *args):
        """Run the linter. Return (exit code, ERROR lines, WARN lines, full output)."""
        run = subprocess.run(
            [sys.executable, str(LINTER), "--root", str(self.root), *args],
            capture_output=True, text=True, encoding="utf-8",
        )
        out = run.stdout + run.stderr
        errors = [l for l in out.splitlines() if l.startswith("ERROR")]
        warns = [l for l in out.splitlines() if l.startswith("WARN")]
        return run.returncode, errors, warns, out


class LintTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.wiki = Wiki(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def lint(self, *args):
        self.wiki.finish()
        code, errors, warns, out = self.wiki.lint(*args)
        self.assertNotIn("Traceback", out)
        return code, errors, warns

    def pending(self):
        self.wiki.finish()
        _, _, _, out = self.wiki.lint("--pending")
        return out

    def assertHas(self, lines, *parts):
        """Assert that one line holds all parts."""
        self.assertTrue(any(all(p in l for p in parts) for l in lines), f"no line with {parts} in {lines}")

    def assertHasNot(self, lines, *parts):
        self.assertFalse(any(all(p in l for p in parts) for l in lines), f"a line with {parts} in {lines}")


class BaselineTest(LintTestCase):
    def test_minimal_wiki_is_clean(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.page("pipeline", sources=["2026-12-01-kickoff"], body="See [[2026-12-01-kickoff]].\n")
        self.wiki.write("wiki/overview.md", Wiki.frontmatter("overview", status="active") + "[[pipeline]]\n")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors, warns), (0, [], []))

    def test_real_repo_has_no_errors(self):
        run = subprocess.run([sys.executable, str(LINTER)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class OrphanTest(LintTestCase):  # item 5
    def test_links_from_special_pages_do_not_count(self):
        self.wiki.page("lonely")
        self.wiki.write("wiki/log.md", "# Log\n- [[lonely]]\n")
        self.wiki.write("wiki/todos.md", "# TODOs\n[[lonely]] [[Progress Board]]\n")
        _, _, warns = self.lint()
        self.assertHas(warns, "lonely.md", "orphan")

    def test_link_from_content_page_counts(self):
        self.wiki.page("lonely")
        self.wiki.page("friend", body="See [[lonely]].\n")
        self.wiki.write("wiki/overview.md", Wiki.frontmatter("overview", status="active") + "[[friend]]\n")
        _, _, warns = self.lint()
        self.assertHasNot(warns, "orphan")


class ParsingTest(LintTestCase):  # item 6
    def topic(self, created=TODAY, updated=TODAY, type_="topic"):
        fm = f"---\ntype: {type_}\ncreated: {created}\nupdated: {updated}\nsources: []\ntags: []\naliases: [Dated]\nkind: concept\n---\n"
        self.wiki.page("dated", fm=fm)
        self.wiki.write("wiki/overview.md", Wiki.frontmatter("overview", status="active") + "[[dated]]\n")

    def test_invalid_updated_date_is_an_error(self):
        self.topic(updated="2026-13-45")
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "dated.md", "'updated' is not a valid", "2026-13-45")

    def test_invalid_created_date_is_an_error(self):
        self.topic(created="2026-02-30")
        _, errors, _ = self.lint()
        self.assertHas(errors, "'created' is not a valid", "2026-02-30")

    def test_updated_before_created_is_a_warning(self):
        self.topic(created=TODAY, updated="2020-01-01")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "earlier than 'created'")

    def test_yaml_quotes_are_removed(self):
        self.topic(created=f'"{TODAY}"', updated=f"'{TODAY}'", type_="'topic'")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors, warns), (0, [], []))

    def test_bom_before_frontmatter(self):
        self.topic()
        path = self.wiki.root / "wiki/topics/dated.md"
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_invalid_utf8_is_an_error(self):
        self.topic()
        self.wiki.write("wiki/topics/broken.md", b"---\ntype: topic\n\xff\xfe\n---\n")
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "broken.md", "not valid UTF-8")

    def test_nfd_raw_name_matches_nfc_source(self):
        nfc = unicodedata.normalize("NFC", "raw/notes/café.md")
        self.wiki.write(unicodedata.normalize("NFD", nfc), "x\n")
        self.wiki.source("2026-12-01-cafe", raw=nfc)
        self.wiki.finish()
        _, _, _, out = self.wiki.lint("--pending")
        self.assertIn("No pending raw files.", out)

    def test_hash_in_skip_path_is_not_a_comment(self):
        self.wiki.write("raw/notes/b#1.md", "x\n")
        self.wiki.write("raw/notes/c.md", "x\n")
        self.wiki.write("scripts/ingest-skip.txt", "# header\nraw/notes/b#1.md\nraw/notes/c.md  # why\n")
        self.wiki.finish()
        _, _, _, out = self.wiki.lint("--pending")
        self.assertIn("No pending raw files.", out)


class LinkTest(LintTestCase):  # item 7
    def body(self, body):
        self.wiki.page("host", body=body)
        self.wiki.write("wiki/overview.md", Wiki.frontmatter("overview", status="active") + "[[host]]\n")

    def test_links_in_fences_and_comments_are_ignored(self):
        self.body("~~~\n[[a]]\n~~~\n```\n[[b]]\n```\n%% [[c]] %%\n<!-- [[d]]\n-->\n`[[e]]`\n")
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_escaped_alias_in_table(self):
        self.body("| a | [[overview\\|Ov]] | [[overview#Goal\\|G]] |\n")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors, warns), (0, [], []))

    def test_attachment_found_by_name(self):
        self.wiki.write("raw/assets/diagram.png", "png")
        self.body("![[diagram.png]] ![[assets/diagram.png]] [[spec.pdf]]\n")
        self.wiki.write("raw/resources/spec.pdf", "pdf")
        self.wiki.write("scripts/ingest-skip.txt", "raw/resources/spec.pdf\n")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors, warns), (0, [], []))

    def test_missing_attachment_is_an_error(self):
        self.body("![[missing.png]]\n")
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "missing attachment [[missing.png]]")
        self.assertHasNot(errors, "broken link")

    def test_attachment_case_mismatch_is_a_warning(self):
        self.wiki.write("raw/assets/Diagram.png", "png")
        self.body("![[diagram.png]]\n")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "case mismatch [[diagram.png]]")

    def test_page_case_mismatch_is_a_warning(self):
        self.body("[[Overview]]\n")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "case mismatch [[Overview]]", "page is overview")

    def test_broken_link_is_an_error(self):
        self.body("[[nowhere]]\n")
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "broken link [[nowhere]]")


class RulesTest(LintTestCase):  # item 8
    TODO = "## Decisions & actions\n- #todo Do it ^todo-do-it\n\t- **Why:** x\n"
    CARD = "- [ ] Do it [[wiki/sources/2026-12-01-kickoff#^todo-do-it|kickoff]]"

    def test_duplicate_todo_id_is_an_error(self):
        self.wiki.source("2026-12-01-kickoff", body=self.TODO + "- #todo Again ^todo-do-it\n")
        self.wiki.card("todo", self.CARD)
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "^todo-do-it is not unique")

    def test_card_with_matching_block_is_clean(self):
        self.wiki.source("2026-12-01-kickoff", body="[[overview]]\n" + self.TODO)
        self.wiki.card("todo", self.CARD)
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHasNot(warns, "Progress Board")
        self.assertHasNot(warns, "no card")

    def test_card_in_todo_with_missing_block_is_an_error(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.card("todo", self.CARD)
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "#^todo-do-it]] has no such block", "lane TODO")

    def test_card_in_done_with_missing_block_is_a_warning(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.card("done", self.CARD.replace("[ ]", "[x]"))
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "has no such block", "lane Done")

    def test_todo_block_without_card_is_a_warning(self):
        self.wiki.source("2026-12-01-kickoff", body=self.TODO)
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "^todo-do-it has no card")

    def test_card_tags_must_match_the_lane(self):
        self.wiki.source("2026-12-01-kickoff", body=self.TODO + "- #todo Two ^todo-two\n")
        self.wiki.card("triage", self.CARD)
        self.wiki.card("todo", "- [ ] Two #suggested [[wiki/sources/2026-12-01-kickoff#^todo-two|kickoff]]")
        _, _, warns = self.lint()
        self.assertHas(warns, "card in Triage without #suggested: Do it")
        self.assertHas(warns, "#suggested card outside Triage (lane TODO): Two")

    def test_bare_board_link_is_an_error(self):
        self.wiki.source("2026-12-01-kickoff", body=self.TODO)
        self.wiki.card("todo", "- [ ] Do it [[2026-12-01-kickoff#^todo-do-it|kickoff]]")
        _, errors, _ = self.lint()
        self.assertHas(errors, "use the full wiki/sources/... path")

    def test_index_count_missing_is_an_error(self):
        self.wiki.page("topic-a", count="")
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "[[topic-a]] line does not end with '(0 sources)'")

    def test_index_count_mismatch_is_a_warning(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.page("topic-a", sources=["2026-12-01-kickoff"], count=3)
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "[[topic-a]] says 3 sources, the page lists 1")

    def test_block_list_sources_are_counted(self):
        self.wiki.source("2026-12-01-kickoff")
        fm = Wiki.frontmatter("topic").replace("sources: []", 'sources:\n  - "[[2026-12-01-kickoff]]"')
        self.wiki.page("topic-a", fm=fm, count=1)
        _, errors, warns = self.lint()
        self.assertEqual(errors, [])
        self.assertHasNot(warns, "sources, the page lists")

    def test_index_sections_out_of_order_is_a_warning(self):
        index = INDEX.format(sources="", topics="", entities="", decisions="")
        index = index.replace("## Phases", "## Topics-x").replace("## Topics\n", "## Phases\n")
        index = index.replace("## Topics-x", "## Topics")
        self.wiki.finish(index=index)
        code, errors, warns, _ = self.wiki.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "sections are not in the order")

    def test_sources_must_link_to_source_pages(self):
        self.wiki.page("topic-a", sources=["overview"])
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "sources: [[overview]] is not a page of type source")

    def test_status_is_required(self):
        for type_ in ("entity", "decision"):
            self.wiki.page(f"no-status-{type_}", type_=type_, fm=Wiki.frontmatter(type_))
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "no-status-entity.md", "missing 'status'")
        self.assertHas(errors, "no-status-decision.md", "missing 'status'")

    def test_file_names(self):
        self.wiki.page("Bad Name")
        self.wiki.source("kickoff-notes")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "Bad Name.md", "not kebab-case")
        self.assertHas(warns, "kickoff-notes.md", "not YYYY-MM-DD-<slug>.md")


class PendingTest(LintTestCase):
    def test_new_raw_file_is_pending(self):
        self.wiki.write("raw/notes/new.md", "x\n")
        self.assertIn("raw/notes/new.md", self.pending())

    def test_pending_is_a_warning_in_the_full_check(self):
        self.wiki.write("raw/notes/new.md", "x\n")
        code, _, warns = self.lint()
        self.assertEqual(code, 0)
        self.assertHas(warns, "raw/notes/new.md: not ingested yet")

    def test_ingested_skipped_assets_and_dotfiles_are_not_pending(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.write("raw/notes/skip.md", "x\n")
        self.wiki.write("scripts/ingest-skip.txt", "raw/notes/skip.md\n")
        self.wiki.write("raw/assets/pic.png", "png")
        self.wiki.write("raw/notes/.gitkeep", "")
        self.assertIn("No pending raw files.", self.pending())

    def test_multi_file_source_covers_all_raw_files(self):
        self.wiki.write("raw/notes/a.md", "a\n")
        self.wiki.write("raw/notes/b.md", "b\n")
        self.wiki.source("2026-12-01-pair", raw=["raw/notes/a.md", "raw/notes/b.md"])
        self.assertIn("No pending raw files.", self.pending())

    def test_missing_raw_file_is_an_error(self):
        self.wiki.source("2026-12-01-kickoff")
        (self.wiki.root / "raw/meetings/2026-12-01-kickoff.md").unlink()
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "raw file not found")


class HashTest(LintTestCase):  # item 11
    def test_hash_prints_short_sha256_in_order(self):
        self.wiki.write("raw/notes/a.md", "a\n")
        self.wiki.write("raw/notes/b.md", "b\n")
        _, _, _, out = self.wiki.lint("--hash", "raw/notes/b.md", "raw/notes/a.md")
        want = ["sha256:" + hashlib.sha256(t).hexdigest()[:12] for t in (b"b\n", b"a\n")]
        self.assertEqual(out.split(), want)

    def test_hash_of_missing_file_fails(self):
        code, errors, _, _ = self.wiki.lint("--hash", "raw/notes/none.md")
        self.assertEqual(code, 1)
        self.assertHas(errors, "file not found: raw/notes/none.md")



class ChangedRawTest(LintTestCase):  # item 11
    def test_changed_raw_file_is_pending(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.write("raw/meetings/2026-12-01-kickoff.md", "new text\n")
        self.assertIn("raw/meetings/2026-12-01-kickoff.md (changed)", self.pending())
        code, _, warns = self.lint()
        self.assertEqual(code, 0)
        self.assertHas(warns, "raw/meetings/2026-12-01-kickoff.md: changed since ingest")

    def test_unchanged_raw_file_is_not_pending(self):
        self.wiki.source("2026-12-01-kickoff")
        self.assertIn("No pending raw files.", self.pending())

    def test_multi_file_hashes_follow_raw_order(self):
        self.wiki.write("raw/notes/a.md", "a\n")
        self.wiki.write("raw/notes/b.md", "b\n")
        swapped = [self.wiki.hash("raw/notes/b.md"), self.wiki.hash("raw/notes/a.md")]
        self.wiki.source("2026-12-01-pair", raw=["raw/notes/a.md", "raw/notes/b.md"], raw_hash=swapped)
        out = self.pending()
        self.assertIn("raw/notes/a.md (changed)", out)
        self.assertIn("raw/notes/b.md (changed)", out)

    def test_inline_list_of_hashes(self):
        self.wiki.write("raw/notes/a.md", "a\n")
        self.wiki.write("raw/notes/b.md", "b\n")
        hashes = ", ".join(self.wiki.hash(r) for r in ("raw/notes/a.md", "raw/notes/b.md"))
        self.wiki.source("2026-12-01-pair", raw="[raw/notes/a.md, raw/notes/b.md]", raw_hash=f"[{hashes}]")
        self.assertIn("No pending raw files.", self.pending())

    def test_missing_raw_hash_is_a_warning(self):
        self.wiki.source("2026-12-01-kickoff", raw_hash=False)
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "2026-12-01-kickoff.md", "cannot detect changes")

    def test_raw_hash_length_mismatch_is_an_error(self):
        self.wiki.write("raw/notes/a.md", "a\n")
        self.wiki.write("raw/notes/b.md", "b\n")
        self.wiki.source("2026-12-01-pair", raw=["raw/notes/a.md", "raw/notes/b.md"],
                         raw_hash=[self.wiki.hash("raw/notes/a.md")])
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "'raw_hash:' has 1 values, 'raw:' has 2")


class StatusTest(LintTestCase):  # item 12
    ALLOWED = {
        "entity": ("active", "inactive"),
        "phase": ("planned", "active", "done"),
        "decision": ("proposed", "accepted"),
        "overview": ("active", "closed"),
    }

    def status_page(self, type_, status, name=None, **extra):
        name = name or f"{type_}-{status}"
        fm = Wiki.frontmatter(type_, status=status, **extra)
        if type_ == "overview":
            self.wiki.write("wiki/overview.md", fm + "# Overview\n")
        else:
            self.wiki.page(name, type_=type_, fm=fm)

    def test_allowed_values_pass(self):
        for type_, values in self.ALLOWED.items():
            for value in values:
                self.status_page(type_, value)
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_other_values_are_errors(self):
        for type_ in ("entity", "phase", "decision"):
            self.status_page(type_, "done" if type_ == "entity" else "inactive")
        self.status_page("overview", "done")
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "entity-done.md", "status 'done' is not one of: active | inactive")
        self.assertHas(errors, "phase-inactive.md", "is not one of: planned | active | done")
        self.assertHas(errors, "decision-inactive.md", "is not one of: proposed | accepted | superseded")
        self.assertHas(errors, "overview.md", "status 'done' is not one of: active | closed")

    def test_superseded_decision_links_to_a_decision(self):
        self.status_page("decision", "accepted", name="use-bigquery")
        self.status_page("decision", "superseded", name="use-redshift", superseded_by='"[[use-bigquery]]"')
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_superseded_without_link_is_an_error(self):
        self.status_page("decision", "superseded", name="use-redshift")
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "use-redshift.md", "superseded_by:")

    def test_superseded_by_a_non_decision_is_an_error(self):
        self.status_page("decision", "superseded", name="use-redshift", superseded_by='"[[overview]]"')
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "use-redshift.md", "superseded_by:")


class SeriesTest(LintTestCase):
    MEETING = "**Kind:** meeting · **Date:** 2026-12-01\n\nSee [[overview]].\n"

    def meeting(self, name, series=None):
        extra = {} if series is None else {"series": series}
        self.wiki.source(name, body=self.MEETING, **extra)

    def test_meetings_with_series_are_clean(self):
        self.meeting("2026-12-01-arch-review", "arch-review")
        self.meeting("2026-12-08-arch-review", "arch-review")
        self.meeting("2026-12-03-vendor-call", "none")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHasNot(warns, "series")

    def test_meeting_without_series_is_a_warning(self):
        self.meeting("2026-12-01-arch-review")
        code, _, warns = self.lint()
        self.assertEqual(code, 0)
        self.assertHas(warns, "2026-12-01-arch-review.md", "meeting without 'series:'")

    def test_non_meeting_source_needs_no_series(self):
        self.wiki.source("2026-12-01-design-doc", body="**Kind:** doc\n\nSee [[overview]].\n")
        _, _, warns = self.lint()
        self.assertHasNot(warns, "series")

    def test_near_duplicate_series_names_are_a_warning(self):
        self.meeting("2026-12-01-arch-review", "arch-review")
        self.meeting("2026-12-08-arch-review", "arch-reviews")
        _, _, warns = self.lint()
        self.assertHas(warns, "'arch-review' and 'arch-reviews' look like one series")

    def test_series_name_must_be_kebab_case(self):
        self.meeting("2026-12-01-arch-review", "Arch_Review")
        _, _, warns = self.lint()
        self.assertHas(warns, "series 'Arch_Review' is not kebab-case")

    def test_series_on_a_non_source_page_is_a_warning(self):
        self.wiki.source("2026-12-01-kickoff")
        fm = Wiki.frontmatter("topic", ["2026-12-01-kickoff"], series="arch-review")
        self.wiki.page("pipeline", sources=["2026-12-01-kickoff"], fm=fm, body="See [[2026-12-01-kickoff]].\n")
        _, _, warns = self.lint()
        self.assertHas(warns, "pipeline.md", "'series:' is only for source pages")

    def test_series_flag_lists_series_newest_first(self):
        self.meeting("2026-11-01-steerco", "steerco")
        self.meeting("2026-12-01-arch-review", "arch-review")
        self.meeting("2026-12-08-arch-review", "arch-review")
        self.meeting("2026-12-03-vendor-call", "none")
        self.wiki.finish()
        code, _, _, out = self.wiki.lint("--series")
        lines = out.strip().splitlines()
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "arch-review\t2 meetings\tlast 2026-12-08\t[[2026-12-08-arch-review]]")
        self.assertTrue(lines[1].startswith("steerco\t1 meetings\tlast 2026-11-01"))

    def test_series_flag_with_no_meetings(self):
        self.wiki.finish()
        _, _, _, out = self.wiki.lint("--series")
        self.assertIn("No meeting series.", out)

    def test_series_name_lists_its_pages(self):
        self.meeting("2026-12-01-arch-review", '"arch-review"')
        self.meeting("2026-12-08-arch-review", "arch-review")
        self.meeting("2026-11-01-steerco", "steerco")
        self.wiki.finish()
        code, _, _, out = self.wiki.lint("--series", "Arch Review")
        self.assertEqual(code, 0)
        self.assertEqual(out.split(), ["[[2026-12-01-arch-review]]", "[[2026-12-08-arch-review]]"])

    def test_unknown_series_name_is_an_error(self):
        self.wiki.finish()
        code, _, _, out = self.wiki.lint("--series", "nope")
        self.assertEqual(code, 1)
        self.assertIn("no meeting series 'nope'", out)

class IndexMapTest(LintTestCase):
    def index_out(self):
        self.wiki.finish()
        code, _, _, out = self.wiki.lint("--index")
        return code, out.strip().splitlines()

    def test_small_index_reads_in_full(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.page("pipeline", sources=["2026-12-01-kickoff"])
        code, lines = self.index_out()
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], "index.md: 3 entries, read mode: full (full up to 100 entries)")
        self.assertIn("Sources\tlines 6-7\t1 entries", lines)
        self.assertIn("Topics\tlines 10-11\t1 entries", lines)

    def test_large_index_reads_by_section(self):
        for day in range(1, 29):
            for n in range(4):
                self.wiki.source(f"2026-11-{day:02d}-meeting-{n}")
        code, lines = self.index_out()
        self.assertEqual(code, 0)
        self.assertTrue(lines[0].startswith("index.md: 113 entries, read mode: sections"))
        self.assertIn("Sources\tlines 6-118\t112 entries", lines)

    def test_line_ranges_match_the_file(self):
        self.wiki.source("2026-12-01-kickoff")
        self.wiki.page("pipeline", sources=["2026-12-01-kickoff"])
        _, lines = self.index_out()
        text = (self.wiki.root / "wiki/index.md").read_text().splitlines()
        for row in lines[1:]:
            name, rng, _ = row.split("\t")
            first, last = map(int, rng.split()[1].split("-"))
            self.assertEqual(text[first - 1], f"## {name}")
            self.assertTrue(text[last - 1].strip(), f"{name} ends on a blank line")

class PlaceholderTest(unittest.TestCase):
    """Only .claude/project.md and setup-qmd.sh may hold the project placeholders."""

    ALLOWED = {".claude/project.md", "scripts/setup-qmd.sh"}
    PLACEHOLDER = re.compile(r"\{\{(PROJECT|QMD_COLLECTION|DESCRIPTION)\}\}")

    def test_no_placeholders_outside_project_md(self):
        run = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True)
        if run.returncode != 0:
            self.skipTest("not a git checkout")
        found = []
        for rel in run.stdout.splitlines():
            if rel in self.ALLOWED or not rel.endswith((".md", ".sh", ".py", ".json", ".yml")):
                continue
            text = (REPO / rel).read_text(encoding="utf-8", errors="replace")
            found += [f"{rel}:{n}" for n, line in enumerate(text.splitlines(), 1) if self.PLACEHOLDER.search(line)]
        self.assertEqual(found, [], "use 'the collection in .claude/project.md' instead of the placeholder")

if __name__ == "__main__":
    unittest.main()


class AliasTest(LintTestCase):
    def topic(self, name, aliases):
        self.wiki.page(name, fm=Wiki.frontmatter("topic", aliases=aliases))

    def test_missing_aliases_is_an_error(self):
        self.topic("pipeline", None)
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "pipeline.md", "missing 'aliases'")

    def test_empty_aliases_is_an_error(self):
        self.topic("pipeline", "[]")
        _, errors, _ = self.lint()
        self.assertHas(errors, "pipeline.md", "missing 'aliases'")

    def test_special_pages_need_no_aliases(self):
        _, errors, _ = self.lint()
        self.assertHasNot(errors, "aliases")

    def test_inline_block_and_scalar_lists_parse(self):
        self.topic("inline", '["Data pipeline", \'ETL\']  # a comment')
        self.topic("block", "\n  - Ingestion\n  - \"Loader\"")
        self.topic("scalar", "Scheduler  # a comment")
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_quoted_comma_is_one_alias(self):
        self.topic("first-meeting", '["Kickoff, Jan 2026"]')
        self.topic("second-meeting", '["Kickoff", "Jan 2026"]')  # Collides only if the comma splits.
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_alias_matching_another_file_name_is_an_error(self):
        self.topic("pipeline", '["Pipeline"]')
        self.topic("etl", '["pipeline"]')
        _, errors, _ = self.lint()
        self.assertHas(errors, "etl.md", "alias 'pipeline' also names pipeline")
        self.assertHasNot(errors, "topics/pipeline.md")

    def test_same_alias_on_two_pages_is_an_error(self):
        self.topic("plukon-platform", '["Plukon"]')
        self.topic("plukon-client", '["PLUKON"]')
        _, errors, _ = self.lint()
        self.assertHas(errors, "plukon-platform.md", "also names plukon-client")
        self.assertHas(errors, "plukon-client.md", "also names plukon-platform")

    def test_alias_equal_to_own_name_is_allowed(self):
        self.topic("atlantis", '["Atlantis"]')
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_link_breaking_character_is_an_error(self):
        self.topic("pipeline", '["ETL | load"]')
        _, errors, _ = self.lint()
        self.assertHas(errors, "pipeline.md", "breaks links")


class HomeBasesTest(unittest.TestCase):
    """Home.md and overview.md embed Bases views. Each embed must name a .base file and a view in it."""
    EMBED_RE = re.compile(r"!\[\[(_bases/[^\]#|]+\.base)#([^\]|]+)\]\]")

    def test_embeds_name_existing_views(self):
        embeds = []
        for page in ("Home.md", "wiki/overview.md"):
            embeds += self.EMBED_RE.findall((REPO / page).read_text(encoding="utf-8"))
        self.assertTrue(embeds, "no Bases embeds found")
        for base, view in embeds:
            path = REPO / base
            self.assertTrue(path.exists(), f"{base} does not exist")
            names = re.findall(r"^\s+name:\s*(.+?)\s*$", path.read_text(encoding="utf-8"), re.M)
            self.assertIn(view, names, f"{base} has no view named '{view}'")

    def test_home_base_has_nine_table_views(self):
        text = (REPO / "_bases/home.base").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^views:\s*$")
        self.assertEqual(len(re.findall(r"(?m)^\s+- type: table\s*$", text)), 9)

    def test_home_and_bases_are_synced(self):
        text = (REPO / "scripts/sync-template.sh").read_text(encoding="utf-8")
        paths = re.search(r'^SCHEMA_PATHS="([^"]+)"', text, re.M).group(1).split()
        self.assertIn("Home.md", paths)
        self.assertIn("_bases", paths)


class TagTest(LintTestCase):
    def topic(self, name="pipeline", tags="[]", **extra):
        self.wiki.page(name, fm=Wiki.frontmatter("topic", tags=tags, **extra))

    def tag_list(self, *tech):
        self.wiki.write(".claude/tags.md", TAGS.format(tech="".join(f"- {t} — meaning\n" for t in tech)))

    def test_missing_tag_list_is_an_error(self):
        (self.wiki.root / ".claude/tags.md").unlink()
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, ".claude/tags.md is missing")

    def test_unknown_heading_is_an_error(self):
        self.wiki.write(".claude/tags.md", "# Tags\n\n## tools\n- gcp\n")
        _, errors, _ = self.lint()
        self.assertHas(errors, "heading 'tools' is not a namespace")

    def test_listed_tag_is_clean(self):
        self.tag_list("gcp")
        self.topic(tags='["tech/gcp"]')
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHasNot(warns, "tag")

    def test_hash_prefix_is_allowed(self):
        self.tag_list("gcp")
        self.topic(tags='["#tech/gcp"]')
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_tag_without_namespace_is_an_error_with_a_hint(self):
        self.tag_list("gcp")
        self.topic(tags="[gcp]")
        _, errors, _ = self.lint()
        self.assertHas(errors, "pipeline.md", "tag 'gcp' has no namespace", "use tech/gcp")

    def test_unknown_namespace_is_an_error(self):
        self.topic(tags="[tool/gcp]")
        _, errors, _ = self.lint()
        self.assertHas(errors, "tag 'tool/gcp' has an unknown namespace")

    def test_unlisted_value_is_an_error(self):
        self.tag_list("gcp")
        self.topic(tags="[tech/gcp, tech/aws]")
        _, errors, _ = self.lint()
        self.assertHas(errors, "tag 'tech/aws' is not in .claude/tags.md")
        self.assertHasNot(errors, "tech/gcp")

    def test_unused_listed_tag_is_a_warning(self):
        self.tag_list("gcp")
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "tag 'tech/gcp' is not used")


class KindTest(LintTestCase):
    def test_missing_kind_on_topic_is_an_error(self):
        self.wiki.page("pipeline", fm=Wiki.frontmatter("topic", kind=None))
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "pipeline.md", "missing 'kind'", "pattern | lesson | concept")

    def test_wrong_kind_on_entity_is_an_error(self):
        self.wiki.page("acme", type_="entity", fm=Wiki.frontmatter("entity", status="active", kind="pattern"))
        _, errors, _ = self.lint()
        self.assertHas(errors, "acme.md", "kind 'pattern' is not one of")

    def test_kind_on_source_is_an_error(self):
        self.wiki.source("2026-12-01-kickoff", kind="concept")
        _, errors, _ = self.lint()
        self.assertHas(errors, "2026-12-01-kickoff.md", "only for entity and topic")

    def test_topic_without_related_view_is_a_warning(self):
        self.wiki.page("pipeline", related=False)
        code, errors, warns = self.lint()
        self.assertEqual((code, errors), (0, []))
        self.assertHas(warns, "pipeline.md", "'## Related' Base view")


class TagSyncTest(unittest.TestCase):
    def test_sync_creates_a_missing_tag_list_only(self):
        text = (REPO / "scripts/sync-template.sh").read_text(encoding="utf-8")
        self.assertIn('if [ ! -e .claude/tags.md ]', text)
        self.assertIn('git show "$REF:.claude/tags.md" > .claude/tags.md', text)
        self.assertTrue((REPO / ".claude/tags.md").exists())


class OpenQuestionsTest(LintTestCase):
    SECTION = (
        "\n## Open questions\n"
        "- Who owns the job?\n"
        "- Quarantine mechanism is not settled.\n"
        "  - nested detail, not counted\n"
        "- ~~Which region?~~ confirmed by Ana, 2026-12-01\n"
        "- \n"
        "```\n- inside a fence\n```\n"
        "\n## Later\n- not in the section\n"
    )

    def topic(self, body="See [[overview]].\n", **extra):
        self.wiki.page("pipeline", fm=Wiki.frontmatter("topic", **extra), body=body)
        return self.wiki.root / "wiki/topics/pipeline.md"

    def test_correct_count_is_clean(self):
        self.topic(body="See [[overview]].\n" + self.SECTION, open_questions=2)
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_missing_field_is_an_error(self):
        self.topic(body=self.SECTION)
        code, errors, _ = self.lint()
        self.assertEqual(code, 1)
        self.assertHas(errors, "pipeline.md", "open_questions: missing", "has 2")

    def test_wrong_count_is_an_error(self):
        self.topic(body=self.SECTION, open_questions=3)
        _, errors, _ = self.lint()
        self.assertHas(errors, "pipeline.md", "open_questions: 3, but the section has 2")

    def test_field_without_section_is_an_error(self):
        self.topic(open_questions=0)
        _, errors, _ = self.lint()
        self.assertHas(errors, "pipeline.md", "no '## Open questions' section")

    def test_trailing_comment_is_ignored(self):
        self.topic(body="See [[overview]].\n" + self.SECTION, open_questions="2  # set by --fix-counts")
        code, errors, _ = self.lint()
        self.assertEqual((code, errors), (0, []))

    def test_fix_counts_inserts_corrects_and_removes(self):
        missing = self.topic(body="See [[overview]].\n" + self.SECTION)
        self.wiki.page("wrong", fm=Wiki.frontmatter("topic", open_questions=5, updated="2020-01-01"),
                       body="See [[pipeline]].\n" + self.SECTION)
        self.wiki.page("extra", fm=Wiki.frontmatter("topic", open_questions=1), body="See [[wrong]].\n")
        self.wiki.write("wiki/overview.md", Wiki.frontmatter("overview", status="active") + "[[extra]]\n")
        self.wiki.finish()
        _, _, _, out = self.wiki.lint("--fix-counts")
        self.assertIn("3 pages fixed", out)
        wrong = (self.wiki.root / "wiki/topics/wrong.md").read_text(encoding="utf-8")
        self.assertIn("open_questions: 2\n", wrong)
        self.assertIn("updated: 2020-01-01\n", wrong)  # never bumped
        self.assertIn("open_questions: 2\n", missing.read_text(encoding="utf-8"))
        self.assertNotIn("open_questions", (self.wiki.root / "wiki/topics/extra.md").read_text(encoding="utf-8"))
        _, _, _, again = self.wiki.lint("--fix-counts")
        self.assertIn("0 pages fixed", again)
        code, errors, _, _ = self.wiki.lint()
        self.assertEqual((code, errors), (0, []))

    def test_fix_counts_keeps_a_bom(self):
        path = self.topic(body=self.SECTION)
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        self.wiki.finish()
        self.wiki.lint("--fix-counts")
        self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf---\n"))
        self.assertIn(b"open_questions: 2\n", path.read_bytes())


class StopHookTest(unittest.TestCase):
    def test_hook_fixes_counts_before_linting(self):
        text = (REPO / ".claude/hooks/lint_on_stop.py").read_text(encoding="utf-8")
        self.assertLess(text.index('"--fix-counts"'), text.index("lint = subprocess.run("))
