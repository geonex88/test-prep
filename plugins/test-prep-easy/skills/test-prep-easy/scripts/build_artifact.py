#!/usr/bin/env python3
"""Pack a session into ONE self-contained HTML file: the quiz page, its
scripts, the questions of every round so far, and any diagram images.

    python3 build_artifact.py --session <dir> --out <file.html> [--history-root <dir>]

The file needs no helper server. Open it in any browser, or show it as an
artifact in Claude.ai. Grading happens in the page, students check their own
written answers against the model answer, and "Make round N" gives a note to
paste into the chat. Math uses KaTeX from a CDN when online and stays readable
as plain text when not. --history-root adds earlier sessions of the same course
so the readiness meter covers all of them. Standard library only.
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
sys.path.insert(0, str(HERE))
from server import session_state  # noqa: E402

KATEX_CDN = "https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9"


def inline_script(html: str, src: str, path: Path) -> str:
    code = path.read_text(encoding="utf-8").replace("</script", "<\\/script")
    tag = re.compile(r'<script src="' + re.escape(src) + r'"></script>')
    if not tag.search(html):
        raise SystemExit(f"page has no <script src=\"{src}\"> to inline")
    return tag.sub(lambda m: "<script>\n" + code + "\n</script>", html, count=1)


def embed_json(obj) -> str:
    # JSON inside <script type="application/json">: only "</" needs escaping
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def build(session: Path, history_root: Path | None = None) -> str:
    state = session_state(session)
    if not state["rounds"]:
        raise SystemExit(f"no round-N/quiz.json in {session}")
    media = {}
    for r in state["rounds"]:
        for q in r["quiz"].get("questions", []):
            src = (q.get("image") or {}).get("src")
            if src and src not in media:
                f = (session / src).resolve()
                if session.resolve() in f.parents and f.is_file():
                    mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                    media[src] = f"data:{mime};base64,{base64.b64encode(f.read_bytes()).decode()}"
    history = []
    course = (state["session"] or {}).get("course")
    if history_root and course:
        import progress
        for d in progress.course_sessions(history_root, course):
            if Path(d).resolve() != session.resolve():
                history += session_state(d)["rounds"]
    data = {"session": state["session"], "rounds": state["rounds"], "media": media, "history": history}

    html = (ASSETS / "quiz.html").read_text(encoding="utf-8")
    html = inline_script(html, "engine.js", ASSETS / "engine.js")
    html = inline_script(html, "/assets/exports.js", ASSETS / "exports.js")
    html = html.replace('<link rel="stylesheet" href="/assets/fonts/fonts.css">\n', "")
    html = html.replace("/assets/katex/katex.min.css", f"{KATEX_CDN}/katex.min.css")
    html = html.replace("/assets/katex/katex.min.js", f"{KATEX_CDN}/katex.min.js")
    html = html.replace("/assets/katex/contrib/auto-render.min.js", f"{KATEX_CDN}/contrib/auto-render.min.js")
    blob = f'<script type="application/json" id="tp-data">{embed_json(data)}</script>\n'
    if "<script" not in html:
        raise SystemExit("unexpected page layout")
    # the data must come before the page's own scripts read it
    return html.replace("<script", blob + "<script", 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--history-root", help="folder holding all sessions (adds earlier sessions of the same course)")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(Path(a.session), Path(a.history_root) if a.history_root else None), encoding="utf-8")
    print(f"{out}  ({out.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
