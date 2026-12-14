#!/usr/bin/env python3
"""Claude Code PreToolUse hook for Bash: block shell commands that change raw/.

raw/ holds the human's sources and is immutable (see CLAUDE.md, Layers).
The permission rules in .claude/settings.json stop Edit and Write on raw/.
This hook stops the Bash commands that do the same:
  - rm, rmdir, unlink, shred or truncate on a raw/ path
  - mv from or to a raw/ path
  - cp, ln, install or rsync onto a raw/ path
  - sed -i or perl -i on a raw/ file
  - tee, or a > or >> redirection, into raw/
  - find raw/ ... -delete
  - git rm or git mv of a raw/ path

Input: the hook JSON on stdin (tool_input.command, cwd).
Exit 0: allow. Exit 2: block, with the reason on stderr for Claude.
The check is conservative. It looks for clear writes only, and it allows commands that it cannot parse.
"""
import json
import os
import re
import shlex
import sys

ROOT = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "raw")

SEPARATORS = {";", "&&", "||", "|", "&", "|&", "\n", "(", ")"}
WRAPPERS = {"sudo", "command", "builtin", "exec", "nohup", "time", "env", "xargs"}
SHELLS = {"sh", "bash", "zsh", "dash"}
DELETE = {"rm", "rmdir", "unlink", "shred", "truncate"}
COPY = {"cp", "ln", "install", "rsync"}  # the last path argument (or -t DIR) is the target


def in_raw(token, cwd):
    """True if the path token points at raw/ or into it."""
    if not token or token.startswith("-"):
        return False
    path = os.path.expanduser(token)
    path = os.path.normpath(path if os.path.isabs(path) else os.path.join(cwd, path))
    # Compare without symlink resolution first: raw/ paths may not exist yet.
    for p in {path, os.path.realpath(path)}:
        if p == RAW or p.startswith(RAW + os.sep):
            return True
    return False


HEREDOC_RE = re.compile(r"(?<!<)<<-?(?!<)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")  # not <<< here-strings


def drop_heredoc_bodies(command):
    """Remove heredoc bodies. They are data, not commands."""
    out, lines, i = [], command.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        for m in HEREDOC_RE.finditer(line):
            end = m.group(2)
            while i < len(lines) and lines[i].strip() != end:
                i += 1
            i += 1  # skip the delimiter line
    return "\n".join(out)


def split_segments(command):
    """Split a shell command into simple commands (lists of tokens). None if it cannot be parsed."""
    command = drop_heredoc_bodies(command).replace("\n", " ; ")
    lex = shlex.shlex(command, posix=True, punctuation_chars=";&|()<>")
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        tokens = list(lex)
    except ValueError:
        return None
    segments, current = [], []
    for tok in tokens:
        if tok in SEPARATORS:
            if current:
                segments.append(current)
            current = []
        else:
            current.append(tok)
    if current:
        segments.append(current)
    return segments


def strip_prefix(tokens):
    """Drop variable assignments and wrappers such as sudo or env."""
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            i += 1
        elif tok in WRAPPERS:
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        else:
            break
    return tokens[i:]


def is_operator(tok):
    return bool(tok) and set(tok) <= set("<>&|")


def redirect_targets(tokens):
    """Split tokens into (command tokens, output redirection targets)."""
    rest, targets, i = [], [], 0
    while i < len(tokens):
        tok = tokens[i]
        if is_operator(tok) and i + 1 < len(tokens):
            nxt = tokens[i + 1]
            if rest and rest[-1].isdigit():
                rest.pop()  # the file descriptor in "2>"
            duplicate = tok.endswith("&") and (nxt.isdigit() or nxt == "-")  # 2>&1, >&-
            if ">" in tok and not duplicate:
                targets.append(nxt)
            i += 2  # input files and heredoc words are not command arguments
            continue
        rest.append(tok)
        i += 1
    return rest, targets


def check(command, cwd, depth=0):
    """Return a block reason, or None to allow."""
    segments = split_segments(command)
    if segments is None or depth > 3:
        return None
    for seg in segments:
        seg, targets = redirect_targets(seg)
        for t in targets:
            if in_raw(t, cwd):
                return f"redirection into raw/ ({t})"
        seg = strip_prefix(seg)
        if not seg:
            continue
        name, args = os.path.basename(seg[0]), seg[1:]
        paths = [a for a in args if not a.startswith("-")]

        if name == "cd":
            cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(args[0]))) if args else os.path.expanduser("~")
        elif name in SHELLS and "-c" in args:
            i = args.index("-c")
            if i + 1 < len(args):
                reason = check(args[i + 1], cwd, depth + 1)
                if reason:
                    return reason
        elif name in DELETE:
            hit = next((p for p in paths if in_raw(p, cwd)), None)
            if hit:
                return f"{name} on a raw/ path ({hit})"
        elif name == "mv":
            hit = next((p for p in paths if in_raw(p, cwd)), None)
            if hit:
                return f"mv from or to a raw/ path ({hit})"
        elif name in COPY:
            target = None
            for i, a in enumerate(args):
                if a in ("-t", "--target-directory") and i + 1 < len(args):
                    target = args[i + 1]
                elif a.startswith("--target-directory="):
                    target = a.split("=", 1)[1]
            if target is None and len(paths) >= 2:
                target = paths[-1]
            if target and in_raw(target, cwd):
                return f"{name} onto a raw/ path ({target})"
        elif name == "tee":
            hit = next((p for p in paths if in_raw(p, cwd)), None)
            if hit:
                return f"tee into raw/ ({hit})"
        elif name in ("sed", "gsed", "perl"):
            inplace = any(a == "--in-place" or a.startswith("--in-place=") or re.match(r"^-(?![Mm])[A-Za-z]*i", a) for a in args)
            hit = next((p for p in paths if in_raw(p, cwd)), None)
            if inplace and hit:
                return f"{name} -i on a raw/ file ({hit})"
        elif name == "find":
            if any(a in ("-delete",) for a in args) or ("-exec" in args and any(a in DELETE | {"mv"} for a in args)):
                hit = next((p for p in paths if in_raw(p, cwd)), None)
                if hit:
                    return f"find that deletes or moves files in raw/ ({hit})"
        elif name == "git":
            git_cwd, i = cwd, 0
            while i < len(args) and args[i].startswith("-"):
                if args[i] == "-C" and i + 1 < len(args):
                    git_cwd = os.path.normpath(os.path.join(git_cwd, args[i + 1]))
                    i += 1
                i += 1
            if i < len(args) and args[i] in ("rm", "mv"):
                hit = next((p for p in args[i + 1:] if in_raw(p, git_cwd)), None)
                if hit:
                    return f"git {args[i]} of a raw/ path ({hit})"
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if payload.get("tool_name", "Bash") != "Bash":
        return 0
    command = (payload.get("tool_input") or {}).get("command") or ""
    cwd = payload.get("cwd") or ROOT
    reason = check(command, cwd)
    if reason:
        print(
            f"Blocked: {reason}. raw/ is immutable: read it, but never edit, move or delete it "
            "(CLAUDE.md, Layers). Ask the human to make this change.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
