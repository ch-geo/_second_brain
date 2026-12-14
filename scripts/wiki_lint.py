#!/usr/bin/env python3
"""Structural health check for the project wiki.

Usage:
  python3 scripts/wiki_lint.py                 # full check, exit 1 on errors
  python3 scripts/wiki_lint.py --pending       # list raw files not yet ingested, or changed since ingest
  python3 scripts/wiki_lint.py --stale-days 60 # tune the staleness threshold
  python3 scripts/wiki_lint.py --style         # add writing-style warnings
  python3 scripts/wiki_lint.py --root DIR      # check the wiki repo in DIR (tests use it)
  python3 scripts/wiki_lint.py --hash raw/x.md # print the raw_hash value for each raw file
  python3 scripts/wiki_lint.py --series        # list the meeting series: count, last date, last page
  python3 scripts/wiki_lint.py --series NAME   # list the meeting pages of one series, oldest first
  python3 scripts/wiki_lint.py --index         # index.md sections with line ranges, entry counts and read mode
  python3 scripts/wiki_lint.py --fix-counts    # set 'open_questions:' on every page to its section's count

Errors (exit 1): broken links and missing attachments (wiki and Progress Board cards), index drift,
  missing '(N sources)' on index lines, missing/invalid frontmatter (dates, status values, superseded_by,
  sources: links to non-source pages, raw_hash length), duplicate ^todo- IDs, Triage/TODO cards whose
  block does not exist, files that are not valid UTF-8, missing or empty 'aliases:', an alias with
  | # [ ] or ^, an alias that matches another page's file name or alias (case does not matter),
  a missing .claude/tags.md or a heading in it that is not a namespace, a page tag that is not in
  .claude/tags.md, a missing or invalid 'kind:' on entity/topic pages, 'kind:' on any other page type,
  'open_questions:' missing, wrong, or set on a page without an '## Open questions' section.
Warnings (exit 0): orphan pages (links from index, log and todos do not count), stale pages, pending or
  changed raw files, no raw_hash, case mismatches, wrong '(N sources)' count, index section order,
  #todo blocks without a card, cards in the wrong lane, file names that are not kebab-case,
  meeting source pages without 'series:', series names that are not kebab-case or that look like
  another series name, 'series:' on a page that is not a source, a tag in .claude/tags.md that no page uses,
  a topic page without the '## Related' Base view.
Style warnings (--style, exit 0): sentences over 25 words, vague words in sentences with no number.
Quotes, tables, headings and code are not checked.
An open question is a top-level '- ' bullet under '## Open questions' that is not empty and not struck through (~~).
--fix-counts is the only mode that writes files, and it changes only the 'open_questions:' line. It never bumps 'updated:'.
Raw files listed in scripts/ingest-skip.txt are never pending.
A raw file is pending as "(changed)" when its hash differs from the raw_hash on its source page.
"""
import argparse
import csv
import datetime as dt
import hashlib
import os
import re
import sys
import unicodedata
from pathlib import Path

MEETING_RE = re.compile(r"^\*\*Kind:\*\*\s*meeting\b", re.M | re.I)
NO_SERIES = "none"  # series: none marks a one-off meeting.
INDEX_FULL_READ_MAX = 100  # index.md entries. Above this, the commands read only the sections they need.
SPECIAL = {"index", "log", "todos"}  # todos.md is a Dataview view, not a content page


def set_root(root):
    """Point all paths at the wiki repo in root. The default is the repo that holds this script."""
    global ROOT, WIKI, RAW, SKIP_FILE, BOARD, TAGS_FILE
    ROOT = Path(root).resolve()
    WIKI = ROOT / "wiki"
    RAW = ROOT / "raw"
    SKIP_FILE = ROOT / "scripts" / "ingest-skip.txt"
    BOARD = ROOT / "Progress Board.md"
    TAGS_FILE = ROOT / ".claude" / "tags.md"


set_root(Path(__file__).resolve().parent.parent)
TYPES = {"source", "entity", "topic", "phase", "decision", "analysis", "overview"}
REQUIRED = ("type", "created", "updated", "sources")
KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SOURCE_NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")
# These page types need a 'status' key with one of these values.
# 'kind:' says what an entity or topic page is. Tags hold cross-cutting facets only.
KIND_VALUES = {
    "entity": ("person", "team", "org", "client", "system", "tool", "repo"),
    "topic": ("pattern", "lesson", "concept"),
}
OPEN_Q_RE = re.compile(r"^## Open questions\s*$", re.M)
OPEN_Q_FIELD_RE = re.compile(r"^open_questions:.*\n", re.M)
NAMESPACES = ("client", "tech", "theme", "process")  # The headings of .claude/tags.md
RELATED_RE = re.compile(r"^## Related\s*\n+```base\n", re.M)  # The live hub view on topic pages
STATUS_VALUES = {
    "entity": ("active", "inactive"),
    "phase": ("planned", "active", "done"),
    "decision": ("proposed", "accepted", "superseded"),
    "overview": ("active", "closed"),
}
# [[target#heading|alias]]. In a table the alias pipe is escaped: [[target\|alias]].
LINK_RE = re.compile(r"\[\[([^\]|#\\]+)(?:#[^\]|]*?)?(?:\\?\|[^\]]*)?\]\]")
BLOCK_LINK_RE = re.compile(r"\[\[([^\]|#\\]+)#\^([\w-]+)")
# Text that Obsidian does not render as links: code fences, inline code, %% %% and <!-- --> comments.
CODE_RE = re.compile(r"```.*?```|~~~.*?~~~|%%.*?%%|<!--.*?-->|`[^`\n]*`", re.S)
ATTACHMENT_RE = re.compile(r"\.[A-Za-z0-9]{1,5}$")  # [[file.png]]: a file extension that is not .md
TODO_ID_RE = re.compile(r"\^(todo-[\w-]+)\s*$", re.M)  # block ID at the end of a line
DETAILS_RE = re.compile(r"^\s*- #todo\b.*\^(todo-[\w-]+)\s*$", re.M)  # TODO details block on a source page
CARD_RE = re.compile(r"^\s*- \[.\]\s*")
AGENT_LANES = {"Triage", "TODO"}  # The only lanes that ingest writes to
INDEX_ORDER = ["Overview", "Sources", "Phases", "Topics", "Entities", "Decisions", "Analyses"]
INDEX_COUNT_RE = re.compile(r"\((\d+) sources?\)\s*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
COMMENT_RE = re.compile(r"(?:^|\s)#.*")  # a # inside a path is not a comment
MAX_WORDS = 25  # ASD-STE100 limit for descriptions (procedures: 20)
VAGUE_RE = re.compile(
    r"\b(significantly|substantially|considerably|greatly|drastically|dramatically|hugely|massively"
    r"|various|numerous|a lot|lots of|very|improved|enhanced|optimi[sz]ed|robust|seamless(?:ly)?)\b",
    re.I,
)
ALIAS_BAD_RE = re.compile(r"[|#\[\]^]")  # These characters break [[links]].
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[`*\"(])")


def unquote(value):
    """Remove one pair of YAML quotes from a scalar: "2026-01-01" or 'source'."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_frontmatter(text):
    """Return a flat dict of top-level frontmatter keys, or None if absent."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fm, key = {}, None
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key = m.group(1)
            fm[key] = unquote(m.group(2).strip())
        elif key and line.startswith((" ", "-")):
            fm[key] = (fm[key] + "\n" + line).strip()
    return fm


def parse_date(fm, key, where, errors):
    """Return the date in fm[key], or None. Record an error for a value that is not a real date."""
    value = fm.get(key, "")
    if not value:
        return None
    if DATE_RE.match(value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:  # For example 2026-13-45: the shape is correct, the date does not exist.
            pass
    errors.append(f"{where}: '{key}' is not a valid YYYY-MM-DD date: {value!r}")
    return None


def raw_paths(value):
    """Extract raw/... paths from a frontmatter `raw:` value (scalar, inline or block list)."""
    items = []
    for line in (value or "").splitlines():
        line = line.strip().removeprefix("- ").strip("[]")
        items += line.split(",") if line.count("raw/") > 1 else [line]
    paths = (i.strip().strip("\"'") for i in items)
    return [p for p in paths if p.startswith("raw/") and "<" not in p]


def raw_hash(path):
    """Return the raw_hash value for a file: sha256 and the first 12 hex characters."""
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def read_text(path):
    """Return (text, error). Decode as UTF-8 and remove a byte order mark (BOM)."""
    try:
        return path.read_bytes().decode("utf-8-sig"), None
    except UnicodeDecodeError as e:
        return "", f"not valid UTF-8 ({e.reason} at byte {e.start})"


def links(text):
    """Return the link targets in text, without code and comments. [[page.md]] gives page."""
    targets = (t.strip() for t in LINK_RE.findall(CODE_RE.sub("", text)))
    return {t[:-3] if t.lower().endswith(".md") else t for t in targets}


def attachments():
    """Map each lowercase file name in the repo to its paths. Obsidian finds attachments by name."""
    found = {}
    for folder, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".")]  # skip .git, .obsidian, .claude
        for n in names:
            path = (Path(folder) / n).relative_to(ROOT).as_posix()
            found.setdefault(n.lower(), []).append(path)
    return found


def load_pages():
    pages = {}
    for path in sorted(WIKI.rglob("*.md")):
        text, error = read_text(path)
        pages[path.stem] = {
            "path": path,
            "text": text,
            "error": error,
            "fm": parse_frontmatter(text),
            "links": links(text),
        }
    return pages


def skipped():
    """Raw paths deliberately not ingested (one per line, # comments allowed).

    A comment starts with # at the start of a line or after whitespace, so raw/notes/b#1.md is a path.
    """
    if not SKIP_FILE.exists():
        return set()
    lines = (COMMENT_RE.sub("", l).strip() for l in read_text(SKIP_FILE)[0].splitlines())
    return {l for l in lines if l}


def nfc(path):
    """Normalize a path to NFC. macOS can store file names as NFD."""
    return unicodedata.normalize("NFC", path)


def raw_hashes(value):
    """Extract the sha256:... values from a frontmatter `raw_hash:` value (scalar, inline or block list)."""
    return re.findall(r"sha256:[0-9a-fA-F]+", value or "")


def pending(pages):
    """Return [(raw path, changed)]. changed is True for an ingested file whose hash differs from raw_hash."""
    ingested, changed = skipped(), set()
    for p in pages.values():
        fm = p["fm"]
        if fm and fm.get("type") == "source":
            raws = raw_paths(fm.get("raw"))
            ingested.update(raws)
            hashes = raw_hashes(fm.get("raw_hash"))
            if len(hashes) == len(raws):  # The lint check reports a length mismatch.
                for raw, stored in zip(raws, hashes):
                    file = ROOT / raw
                    if file.is_file() and raw_hash(file) != stored.lower():
                        changed.add(raw)
    ingested = {nfc(i) for i in ingested}
    files = [
        f.relative_to(ROOT).as_posix()
        for f in sorted(RAW.rglob("*"))
        if f.is_file() and not f.name.startswith(".") and "assets" not in f.relative_to(RAW).parts
    ]
    return [(f, False) for f in files if nfc(f) not in ingested] + [(f, True) for f in sorted(changed)]


def board_cards(board):
    """Yield (lane, card line) for each card. A lane starts at a '## ' heading."""
    lane = None
    for line in board.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            lane = heading.group(1)
        elif lane and CARD_RE.match(line):
            yield lane, line


def check_board(pages, errors, warnings):
    """Check the links, block IDs and lanes of the cards on the Progress Board."""
    if not BOARD.exists():
        return
    board, error = read_text(BOARD)
    if error:
        errors.append(f"{BOARD.name}: {error}")
        return
    board = CODE_RE.sub("", board)
    # Cards use path-qualified links (wiki/sources/x): a raw file usually shares the stem.
    board_page = lambda t: next((p for p in pages.values() if p["path"] == ROOT / f"{t.strip()}.md"), None)
    for target in sorted(links(board)):
        if not board_page(target):
            hint = " (use the full wiki/sources/... path)" if target.strip() in pages else ""
            errors.append(f"{BOARD.name}: broken link [[{target.strip()}]]{hint}")

    carded = set()  # (page path, block ID) for each card link, in all lanes
    for lane, card in board_cards(board):
        title = re.sub(r"\[\[[^\]]*\]\]|@\{[^}]*\}", "", CARD_RE.sub("", card)).strip()[:50]
        for target, block in BLOCK_LINK_RE.findall(card):
            page = board_page(target)
            if not page:
                continue  # The broken link check above reports it.
            carded.add((page["path"], block))
            if not re.search(rf"\^{re.escape(block)}\s*$", page["text"], re.M):
                msg = f"{BOARD.name}: [[{target.strip()}#^{block}]] has no such block (lane {lane})"
                # The agent writes only to Triage and TODO. A card in a later lane can outlive its block.
                (errors if lane in AGENT_LANES else warnings).append(msg)
        suggested = re.search(r"(?<!\S)#suggested\b", card)
        if lane == "Triage" and not suggested:
            warnings.append(f"{BOARD.name}: card in Triage without #suggested: {title}")
        elif lane != "Triage" and suggested:
            warnings.append(f"{BOARD.name}: #suggested card outside Triage (lane {lane}): {title}")

    for p in pages.values():
        if p["fm"] and p["fm"].get("type") == "source":
            for block in DETAILS_RE.findall(CODE_RE.sub("", p["text"])):
                if (p["path"], block) not in carded:
                    rel = p["path"].relative_to(ROOT).as_posix()
                    warnings.append(f"{rel}: #todo block ^{block} has no card on {BOARD.name}")


def source_links(fm):
    """Return the link targets in the frontmatter 'sources:' list."""
    return [t.strip() for t in LINK_RE.findall(fm.get("sources", ""))]


def yaml_list(value):
    """Return the items of a frontmatter list: inline [a, "b, c"] or block '- a' lines. Drop a trailing # comment."""
    value = (value or "").strip()
    if not value:
        return []
    if value.startswith("["):
        inner = value[1:value.rfind("]")] if "]" in value else value[1:]
        rows = list(csv.reader([inner], skipinitialspace=True, quotechar='"'))
        items = rows[0] if rows else []
    else:
        items = [line.strip().removeprefix("- ") for line in value.splitlines() if line.strip().startswith("- ")]
        if not items:  # A scalar: aliases: Plukon
            items = [re.sub(r"\s+#.*$", "", value)]
    return [unquote(i.strip()) for i in items if i.strip()]


def open_questions(text):
    """Return the number of open questions on a page, or None when it has no '## Open questions' section."""
    text = CODE_RE.sub("", text)
    m = OPEN_Q_RE.search(text)
    if not m:
        return None
    section = re.split(r"^#{1,2} ", text[m.end():], maxsplit=1, flags=re.M)[0]
    return sum(1 for line in section.splitlines() if re.match(r"^- \S", line) and not line[2:].startswith("~~"))


def fix_counts(pages):
    """Set 'open_questions:' to the section count on every page, insert or remove it. Return the changed paths."""
    changed = []
    for name, p in pages.items():
        if name in SPECIAL or p["error"] or p["fm"] is None:
            continue
        count, text = open_questions(p["text"]), p["text"]
        end = text.find("\n---", 4) + 1  # start of the closing --- line
        fm, body = text[:end], text[end:]
        if count is None:
            new_fm = OPEN_Q_FIELD_RE.sub("", fm)
        elif OPEN_Q_FIELD_RE.search(fm):
            new_fm = OPEN_Q_FIELD_RE.sub(f"open_questions: {count}\n", fm, count=1)
        else:
            new_fm = fm + f"open_questions: {count}\n"
        if new_fm != fm:
            raw = p["path"].read_bytes()
            bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
            p["path"].write_bytes(bom + (new_fm + body).encode("utf-8"))
            changed.append((p["path"].relative_to(ROOT).as_posix(), count))
    return changed


def load_tags(errors):
    """Return the set of 'namespace/value' tags in .claude/tags.md. Record errors for a bad file."""
    if not TAGS_FILE.exists():
        errors.append(".claude/tags.md is missing (copy it from the template: it lists the allowed tags)")
        return set()
    tags, ns = set(), None
    for n, line in enumerate(TAGS_FILE.read_text(encoding="utf-8").splitlines(), 1):
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            ns = heading.group(1).strip().strip("`").rstrip("/")
            if ns not in NAMESPACES:
                errors.append(f".claude/tags.md:{n}: heading '{ns}' is not a namespace ({' | '.join(NAMESPACES)})")
                ns = None
            continue
        item = re.match(r"^- +`?([^\s`—]+)`?", line)
        if ns and item:
            value = item.group(1)
            if KEBAB_RE.match(value):
                tags.add(f"{ns}/{value}")
            else:
                errors.append(f".claude/tags.md:{n}: tag value '{value}' is not kebab-case")
    return tags


def check_tags(pages, errors, warnings):
    """Every page tag is namespace/value and listed in .claude/tags.md. Warn on listed tags that no page uses."""
    allowed = load_tags(errors)
    if not TAGS_FILE.exists():
        return
    used = set()
    for name, p in pages.items():
        if name in SPECIAL or p["error"] or p["fm"] is None:
            continue
        where = p["path"].relative_to(ROOT).as_posix()
        for tag in yaml_list(p["fm"].get("tags")):
            tag = tag.lstrip("#")
            used.add(tag)
            if tag in allowed:
                continue
            ns = tag.split("/", 1)[0] if "/" in tag else None
            if ns is None:
                hint = " or ".join(f"{n}/{tag}" for n in NAMESPACES if f"{n}/{tag}" in allowed) or "<namespace>/" + tag
                errors.append(f"{where}: tag '{tag}' has no namespace (use {hint}, or add it to .claude/tags.md)")
            elif ns not in NAMESPACES:
                errors.append(f"{where}: tag '{tag}' has an unknown namespace (use {' | '.join(NAMESPACES)})")
            else:
                errors.append(f"{where}: tag '{tag}' is not in .claude/tags.md (add it when 2+ pages need it)")
    for tag in sorted(allowed - used):
        warnings.append(f".claude/tags.md: tag '{tag}' is not used on any page (prune it)")


def check_aliases(pages, errors):
    """Each content page needs 1+ aliases. An alias must not name another page (file name or alias)."""
    owners = {}  # casefolded name -> page stems that claim it
    for name in pages:
        owners.setdefault(name.casefold(), []).append(name)
    claims = []
    for name, p in pages.items():
        if name in SPECIAL or p["error"] or p["fm"] is None:
            continue
        where = p["path"].relative_to(ROOT).as_posix()
        aliases = yaml_list(p["fm"].get("aliases"))
        if not aliases:
            errors.append(f"{where}: frontmatter missing 'aliases' (give the page's plain name)")
        for alias in dict.fromkeys(aliases):
            if ALIAS_BAD_RE.search(alias):
                errors.append(f"{where}: alias '{alias}' has a character that breaks links (| # [ ] ^)")
            elif alias.casefold() != name.casefold():
                claims.append((alias, name, where))
                owners.setdefault(alias.casefold(), []).append(name)
    for alias, name, where in claims:
        others = sorted({o for o in owners[alias.casefold()] if o != name})
        if others:
            errors.append(f"{where}: alias '{alias}' also names {', '.join(others)}")


def check_index(pages, errors, warnings):
    """Check the section order of index.md and the '(N sources)' count on each line."""
    index = pages.get("index")
    if not index:
        return
    folded = {name.lower(): name for name in pages}
    sections = []
    for n, line in enumerate(index["text"].splitlines(), 1):
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            sections += [heading.group(1)] if heading.group(1) in INDEX_ORDER else []
            continue
        entry = re.match(r"^\s*- \[\[([^\]|#\\]+)", line)
        page = pages.get(folded.get(entry.group(1).strip().lower())) if entry else None
        # Source lines and the overview line carry no count.
        if not page or not page["fm"] or page["fm"].get("type") in ("source", "overview"):
            continue
        want, count = len(source_links(page["fm"])), INDEX_COUNT_RE.search(line)
        target = entry.group(1).strip()
        if not count:
            errors.append(f"wiki/index.md:{n}: [[{target}]] line does not end with '({want} sources)'")
        elif int(count.group(1)) != want:
            warnings.append(f"wiki/index.md:{n}: [[{target}]] says {count.group(1)} sources, the page lists {want}")
    if sections != sorted(sections, key=INDEX_ORDER.index):
        warnings.append(f"wiki/index.md: sections are not in the order {', '.join(INDEX_ORDER)}")


def is_meeting(page):
    fm = page["fm"] or {}
    return fm.get("type") == "source" and bool(MEETING_RE.search(page["text"]))


def series_key(name):
    """Fold a series name for near-duplicate detection: arch-reviews, arch_review -> archreview."""
    key = re.sub(r"[^a-z0-9]", "", name.lower())
    return key[:-1] if key.endswith("s") else key


def series(pages):
    """Return {series: [source page names, oldest first]}. Leave out one-off meetings."""
    found = {}
    for name in sorted(pages):
        fm = pages[name]["fm"] or {}
        value = fm.get("series", "").strip()
        if fm.get("type") == "source" and value and value != NO_SERIES:
            found.setdefault(value, []).append(name)
    return found


def check_series(pages, errors, warnings):
    rel = lambda p: p["path"].relative_to(ROOT).as_posix()
    for name, p in pages.items():
        fm = p["fm"] or {}
        if "series" in fm and fm.get("type") != "source":
            warnings.append(f"{rel(p)}: 'series:' is only for source pages")
        elif is_meeting(p) and not fm.get("series", "").strip():
            warnings.append(f"{rel(p)}: meeting without 'series:' (give a series name, or 'none' for a one-off)")
    names = sorted(series(pages))
    for value in names:
        if not KEBAB_RE.match(value):
            warnings.append(f"series '{value}' is not kebab-case (use a-z, 0-9 and -)")
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if series_key(a) == series_key(b):
                warnings.append(f"series '{a}' and '{b}' look like one series (merge them with /refactor)")


def lint(pages, stale_days):
    errors, warnings = [], []
    rel = lambda p: p["path"].relative_to(ROOT).as_posix()

    # Duplicate stems break [[name]] resolution.
    seen = {}
    for path in WIKI.rglob("*.md"):
        seen.setdefault(path.stem, []).append(path.relative_to(ROOT).as_posix())
    for stem, paths in seen.items():
        if len(paths) > 1:
            errors.append(f"duplicate page name '{stem}': {', '.join(paths)}")

    inbound = {name: set() for name in pages}
    folded = {name.lower(): name for name in pages}  # Obsidian matches names case-insensitively.
    files = None
    for name, p in pages.items():
        for target in sorted(p["links"]):
            if target in pages:
                inbound[target].add(name)
            elif target.lower() in folded:
                inbound[folded[target.lower()]].add(name)
                warnings.append(f"{rel(p)}: case mismatch [[{target}]] (page is {folded[target.lower()]})")
            elif ATTACHMENT_RE.search(target):
                files = attachments() if files is None else files
                paths = files.get(Path(target).name.lower(), [])
                if "/" in target:  # [[folder/file.png]]: the path must also match.
                    paths = [f for f in paths if f.lower().endswith(target.lower())]
                exact = [f for f in paths if f.endswith(Path(target).name)]
                if not paths:
                    errors.append(f"{rel(p)}: missing attachment [[{target}]]")
                elif not exact:
                    warnings.append(f"{rel(p)}: case mismatch [[{target}]] (file is {paths[0]})")
            elif not (name in SPECIAL and (ROOT / f"{target}.md").exists()):
                errors.append(f"{rel(p)}: broken link [[{target}]]")

    check_board(pages, errors, warnings)
    check_index(pages, errors, warnings)
    check_series(pages, errors, warnings)
    check_aliases(pages, errors)
    check_tags(pages, errors, warnings)

    index = pages.get("index")
    indexed = {t.lower() for t in index["links"]} if index else set()
    if not index:
        errors.append("wiki/index.md is missing")

    today = dt.date.today()
    for name, p in pages.items():
        if p["error"]:
            errors.append(f"{rel(p)}: {p['error']}")
            continue
        ids = TODO_ID_RE.findall(CODE_RE.sub("", p["text"]))
        for block in sorted({b for b in ids if ids.count(b) > 1}):
            errors.append(f"{rel(p)}: block ID ^{block} is not unique ({ids.count(block)} times)")
        if name in SPECIAL:
            continue
        if name.lower() not in indexed:
            errors.append(f"{rel(p)}: not listed in index.md")
        # Links from index, log and todos do not count. Each ingest adds them to every page.
        if name != "overview" and not inbound[name] - SPECIAL:
            warnings.append(f"{rel(p)}: orphan (no inbound links besides index, log and todos)")

        fm = p["fm"]
        if fm is None:
            errors.append(f"{rel(p)}: missing frontmatter")
            continue
        for key in REQUIRED:
            if key not in fm:
                errors.append(f"{rel(p)}: frontmatter missing '{key}'")
        if fm.get("type") and fm["type"] not in TYPES:
            errors.append(f"{rel(p)}: unknown type '{fm['type']}'")
        if not KEBAB_RE.match(name):
            warnings.append(f"{rel(p)}: file name is not kebab-case (use a-z, 0-9 and -)")
        elif fm.get("type") == "source" and not SOURCE_NAME_RE.match(name):
            warnings.append(f"{rel(p)}: source file name is not YYYY-MM-DD-<slug>.md")
        kinds = KIND_VALUES.get(fm.get("type"))
        if kinds and not fm.get("kind"):
            errors.append(f"{rel(p)}: frontmatter missing 'kind' (required on {fm['type']} pages: {' | '.join(kinds)})")
        elif kinds and fm["kind"] not in kinds:
            errors.append(f"{rel(p)}: kind '{fm['kind']}' is not one of: {' | '.join(kinds)}")
        elif not kinds and fm.get("kind"):
            errors.append(f"{rel(p)}: 'kind:' is only for entity and topic pages")
        count = open_questions(p["text"])
        field = fm.get("open_questions")
        field = None if field is None else re.sub(r"\s+#.*$", "", field).strip()
        if count is not None and field is None:
            errors.append(f"{rel(p)}: open_questions: missing (the section has {count}; run wiki_lint.py --fix-counts)")
        elif count is not None and field != str(count):
            errors.append(f"{rel(p)}: open_questions: {field}, but the section has {count} (run wiki_lint.py --fix-counts)")
        elif count is None and field is not None:
            errors.append(f"{rel(p)}: open_questions: set, but the page has no '## Open questions' section (run wiki_lint.py --fix-counts)")
        if fm.get("type") == "topic" and not RELATED_RE.search(p["text"]):
            warnings.append(f"{rel(p)}: topic page without the '## Related' Base view (copy it from _templates/wiki/topic.md)")
        allowed = STATUS_VALUES.get(fm.get("type"))
        if allowed and "status" not in fm:
            errors.append(f"{rel(p)}: frontmatter missing 'status' (required on {fm['type']} pages)")
        elif allowed and fm["status"] not in allowed:
            errors.append(f"{rel(p)}: status '{fm['status']}' is not one of: {' | '.join(allowed)}")
        if fm.get("type") == "decision" and fm.get("status") == "superseded":
            new = [t.strip() for t in LINK_RE.findall(fm.get("superseded_by", ""))]
            ref = pages.get(folded.get(new[0].lower())) if new else None
            if not ref or (ref["fm"] or {}).get("type") != "decision":
                errors.append(f"{rel(p)}: a superseded decision needs 'superseded_by:' with a [[link]] to a decision page")
        for target in source_links(fm):
            ref = pages.get(folded.get(target.lower()))
            if ref and (ref["fm"] or {}).get("type") != "source":  # A missing page is a broken link above.
                errors.append(f"{rel(p)}: sources: [[{target}]] is not a page of type source")
        if fm.get("type") == "source" and not raw_paths(fm.get("raw")):
            errors.append(f"{rel(p)}: source page without 'raw:' path")
        if fm.get("type") == "source":
            raws, hashes = raw_paths(fm.get("raw")), raw_hashes(fm.get("raw_hash"))
            if not hashes:
                warnings.append(f"{rel(p)}: no 'raw_hash:', so the linter cannot detect changes (use --hash)")
            elif len(hashes) != len(raws):
                errors.append(f"{rel(p)}: 'raw_hash:' has {len(hashes)} values, 'raw:' has {len(raws)}")
        for raw in raw_paths(fm.get("raw")):
            if not (ROOT / raw).exists():
                errors.append(f"{rel(p)}: raw file not found: {raw}")
        created = parse_date(fm, "created", rel(p), errors)
        updated = parse_date(fm, "updated", rel(p), errors)
        if updated and (today - updated).days > stale_days:
            warnings.append(f"{rel(p)}: stale (updated {updated})")
        if created and updated and updated < created:
            warnings.append(f"{rel(p)}: 'updated' ({updated}) is earlier than 'created' ({created})")

    for target in sorted(t for t in (index["links"] if index else ()) if t.lower() not in folded):
        errors.append(f"wiki/index.md: entry [[{target}]] has no page")

    return errors, warnings


def prose_lines(text):
    """Yield (line number, plain text) for prose lines: no frontmatter, code, quotes, tables or headings."""
    in_fm = text.startswith("---\n")
    in_code = False
    for n, line in enumerate(text.splitlines(), 1):
        if in_fm:
            in_fm = not (n > 1 and line == "---")
            continue
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        s = line.strip()
        if in_code or not s or s.startswith(("#", ">", "|", "<", "%%")) or "**Quote:**" in s:
            continue
        s = re.sub(r"^(?:[-*+]|\d+\.)\s+(?:\[.\]\s+)?", "", s)
        s = re.sub(r"\[\[(?:[^\]|]+\|)?([^\]]+)\]\]", r"\1", s)  # [[page|alias]] -> alias
        s = re.sub(r"`[^`]*`|\^[\w-]+$|@\{[^}]*\}", "", s).strip()
        if s:
            yield n, s


def style(pages):
    """Writing-style warnings (see CLAUDE.md > Writing style)."""
    warnings = []
    for name, p in pages.items():
        if name in SPECIAL:
            continue
        rel = p["path"].relative_to(ROOT).as_posix()
        for n, line in prose_lines(p["text"]):
            for sentence in SENTENCE_RE.split(line):
                words = len(sentence.split())
                if words > MAX_WORDS:
                    warnings.append(f"{rel}:{n}: sentence has {words} words (max {MAX_WORDS})")
                vague = VAGUE_RE.search(sentence)
                if vague and not re.search(r"\d", sentence):
                    warnings.append(f"{rel}:{n}: vague word '{vague.group(0)}' with no number")
    return warnings


def index_map():
    """Return [(section, first line, last line, entries)] for index.md. Line numbers start at 1."""
    text, _ = read_text(WIKI / "index.md")
    lines = text.splitlines()
    heads = [i for i, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    rows = []
    for a, b in zip(heads, heads[1:]):
        while b > a + 1 and not lines[b - 1].strip():  # Leave out the blank lines before the next heading.
            b -= 1
        entries = sum(1 for l in lines[a + 1:b] if l.startswith("- [["))
        rows.append((lines[a][3:].strip(), a + 1, b, entries))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pending", action="store_true", help="only list raw files not yet ingested")
    ap.add_argument("--stale-days", type=int, default=90)
    ap.add_argument("--style", action="store_true", help="also warn on long sentences and vague words")
    ap.add_argument("--root", type=Path, help="wiki repo to check (default: the repo that holds this script)")
    ap.add_argument("--hash", nargs="+", metavar="PATH", help="print the raw_hash of each raw file, in order")
    ap.add_argument("--index", action="store_true",
                    help="list the index.md sections with line ranges, entry counts and the read mode")
    ap.add_argument("--series", nargs="?", const="", metavar="NAME",
                    help="list the meeting series, newest last meeting first; with NAME, list its pages")
    ap.add_argument("--fix-counts", action="store_true",
                    help="set 'open_questions:' on each page to its section count (the only mode that writes)")
    args = ap.parse_args()
    if args.root:
        set_root(args.root)

    if args.hash:
        code = 0
        for path in args.hash:
            file = ROOT / path
            if file.is_file():
                print(raw_hash(file))
            else:
                print(f"ERROR   file not found: {path}", file=sys.stderr)
                code = 1
        return code

    if args.index:
        if not (WIKI / "index.md").is_file():
            print("ERROR   wiki/index.md is missing", file=sys.stderr)
            return 1
        rows = index_map()
        total = sum(r[3] for r in rows)
        mode = "full" if total <= INDEX_FULL_READ_MAX else "sections"
        print(f"index.md: {total} entries, read mode: {mode} (full up to {INDEX_FULL_READ_MAX} entries)")
        for name, first, last, entries in rows:
            print(f"{name}\tlines {first}-{last}\t{entries} entries")
        return 0

    pages = load_pages()
    if args.fix_counts:
        changed = fix_counts(pages)
        for path, count in changed:
            print(f"fixed {path}: open_questions {count if count is not None else 'removed'}")
        print(f"\n{len(changed)} pages fixed")
        return 0
    if args.series:  # NAME: the pages of one series. Case, '-', '_' and spaces do not matter.
        found = series(pages)
        match = [s for s in found if re.sub(r"[-_ ]", "", s.lower()) == re.sub(r"[-_ ]", "", args.series.lower())]
        if not match:
            print(f"ERROR   no meeting series '{args.series}'. Run --series to list them.", file=sys.stderr)
            return 1
        print("\n".join(f"[[{page}]]" for name in match for page in found[name]))
        return 0
    if args.series == "":
        rows = [(members[-1][:10], name, len(members), members[-1]) for name, members in series(pages).items()]
        for last, name, count, page in sorted(rows, reverse=True):
            print(f"{name}\t{count} meetings\tlast {last}\t[[{page}]]")
        if not rows:
            print("No meeting series.")
        return 0

    queue = pending(pages)
    if args.pending:
        print("\n".join(f + (" (changed)" if changed else "") for f, changed in queue) or "No pending raw files.")
        return 0

    errors, warnings = lint(pages, args.stale_days)
    warnings += [f"{f}: changed since ingest" if changed else f"{f}: not ingested yet" for f, changed in queue]
    if args.style:
        warnings += [f"style   {w}" for w in style(pages)]
    for e in errors:
        print(f"ERROR   {e}")
    for w in warnings:
        print(f"WARN    {w}")
    print(f"\n{len(pages)} pages, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
