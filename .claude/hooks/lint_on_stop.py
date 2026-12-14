#!/usr/bin/env python3
"""Claude Code Stop hook: run the wiki linter before Claude finishes a turn that changed wiki/.

Steps:
  1. Exit 0 if stop_hook_active is true. Claude already continued once for this hook, so stop the loop.
  2. Exit 0 if `git status --porcelain wiki/` shows no changes.
  3. Run `python3 scripts/wiki_lint.py --fix-counts`. It sets 'open_questions:' on each page to its section count.
  4. Run `python3 scripts/wiki_lint.py`. It exits 1 on errors only.
  5. On lint errors, exit 2 with the linter output on stderr. Claude then fixes the errors before it stops.
"""
import json
import os
import subprocess
import sys

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.realpath(os.path.join(os.path.dirname(__file__), "..", ".."))


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        payload = {}
    if payload.get("stop_hook_active"):
        return 0

    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", "wiki/"],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 0  # no git: nothing to compare against
    if status.returncode != 0 or not status.stdout.strip():
        return 0

    subprocess.run(
        [sys.executable, os.path.join("scripts", "wiki_lint.py"), "--fix-counts"],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    lint = subprocess.run(
        [sys.executable, os.path.join("scripts", "wiki_lint.py")],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    if lint.returncode == 0:
        return 0
    print(
        "wiki_lint.py found errors in wiki/. Fix them before you finish:\n"
        + (lint.stdout + lint.stderr).strip(),
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
