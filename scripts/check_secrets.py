#!/usr/bin/env python3
"""Find secret values in files before they go into git.

Usage:
  python3 scripts/check_secrets.py               # check all tracked files
  python3 scripts/check_secrets.py --staged      # check the staged version of staged files
  python3 scripts/check_secrets.py FILE [FILE …] # check the given files

The script does two checks:
  1. Plugin settings: in .obsidian/**/data.json and .smart-env/smart_env.json,
     a JSON key that matches api_key, token, secret or password must have an empty value.
  2. Key prefixes: no text file can contain a token that starts with
     sk-ant-, sk-, AKIA, ghp_, xoxb- or xoxp-.

The script prints the file and the key name or the prefix. It never prints the value.
Exit 0: no findings. Exit 1: one or more findings. Exit 2: usage error.
It uses the Python standard library only.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SMART_ENV = ".smart-env/smart_env.json"
KEY_RE = re.compile(r"(?i)(api[_-]?key|token|secret|password)")
# Each prefix needs a minimum length of key characters after it, so prose such as "sk-" does not match.
PREFIX_RE = re.compile(
    r"(?<![A-Za-z0-9_-])(?P<prefix>sk-ant-|sk-|AKIA|ghp_|xox[bp]-)[A-Za-z0-9_-]{16,}"
)
MAX_BYTES = 5 * 1024 * 1024  # skip larger files: they are bundles or media, not settings


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def rel(path):
    """Return the path relative to the repo root (or else to the working directory), with forward slashes."""
    p = Path(path).resolve()
    for base in (ROOT, Path.cwd().resolve()):
        try:
            return p.relative_to(base).as_posix()
        except ValueError:
            pass
    return p.as_posix()


def is_settings_file(path):
    """True for .obsidian/**/data.json and .smart-env/smart_env.json. Takes a repo-relative path."""
    p = path
    return p == SMART_ENV or (p.startswith(".obsidian/") and p.endswith("/data.json"))


def json_findings(obj, trail=""):
    """Yield the key path of each secret-like key that has a non-empty string value."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            here = f"{trail}.{key}" if trail else str(key)
            if KEY_RE.search(str(key)) and isinstance(value, str) and value.strip():
                yield here
            yield from json_findings(value, here)
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from json_findings(value, f"{trail}[{i}]")


def check(path, data):
    """Return a list of finding messages for one file. Messages never hold the value."""
    if b"\0" in data[:8192]:
        return []  # binary file
    text = data.decode("utf-8", errors="replace")
    found = []
    if is_settings_file(path):
        try:
            found += [f"{path}: non-empty value for key '{k}'" for k in json_findings(json.loads(text))]
        except ValueError:
            found.append(f"{path}: not valid JSON, so the key check did not run")
    for n, line in enumerate(text.splitlines(), 1):
        for m in PREFIX_RE.finditer(line):
            found.append(f"{path}:{n}: token with prefix '{m.group('prefix')}'")
    return found


def staged_files():
    out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    return [p for p in out.decode().split("\0") if p]


def tracked_files():
    return [p for p in git("ls-files", "-z").decode().split("\0") if p]


def read(path, staged):
    """Return the file content, or None for a missing, non-regular or too large file."""
    if staged:
        return git("show", f":{path}")  # the staged blob, not the working-tree file
    full = Path(path)
    if not full.is_file() or full.stat().st_size > MAX_BYTES:
        return None
    return full.read_bytes()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--staged", action="store_true", help="check the staged files")
    ap.add_argument("files", nargs="*", help="files to check (default: all tracked files)")
    args = ap.parse_args()
    if args.staged and args.files:
        ap.error("give --staged or files, not both")

    if args.staged:
        paths = staged_files()
    elif args.files:
        paths = args.files  # relative to the working directory
    else:
        paths = [str(ROOT / p) for p in tracked_files()]
    findings = []
    for path in paths:
        data = read(path, args.staged)
        if data is not None and len(data) <= MAX_BYTES:
            findings += check(path if args.staged else rel(path), data)

    for f in findings:
        print(f, file=sys.stderr)
    if findings:
        print(f"check_secrets: {len(findings)} finding(s). Remove the values, then try again.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
