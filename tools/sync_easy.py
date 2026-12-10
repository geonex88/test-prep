#!/usr/bin/env python3
"""Copy the files the no-install plugin shares with the main skill.

    python3 tools/sync_easy.py          # copy
    python3 tools/sync_easy.py --check  # fail if a copy is out of date (CI)

skills/test-prep is the source of truth. Plugins are installed as copies, so
the shared files are real files here, not symlinks.
"""
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills" / "test-prep"
DST = ROOT / "plugins" / "test-prep-easy" / "skills" / "test-prep-easy"
SHARED = [
    "references/question-formats.md", "references/sources.md", "references/rewording.md",
    "references/passages.md", "references/fact-check.md",
    "scripts/server.py", "scripts/status.py", "scripts/validate_quiz.py", "scripts/progress.py",
    "scripts/build_artifact.py", "scripts/import_note.py", "scripts/diagram_preview.py",
    "assets/quiz.html", "assets/engine.js", "assets/exports.js",
]


def main():
    check = "--check" in sys.argv
    stale = []
    for rel in SHARED:
        src, dst = SRC / rel, DST / rel
        if dst.exists() and filecmp.cmp(src, dst, shallow=False):
            continue
        stale.append(rel)
        if not check:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    if check and stale:
        print("Out of date in plugins/test-prep-easy (run tools/sync_easy.py):\n  " + "\n  ".join(stale))
        return 1
    print(("Copied: " + ", ".join(stale)) if stale else "Up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
