#!/usr/bin/env python3
"""Save the note a student pasted from a standalone quiz ("Please make my next
test-prep round. ... {"test_prep":"next_round", ...}") into the session, as if
the helper server had received it:

    python3 import_note.py --session <dir> --note <file with the pasted text>
    python3 import_note.py --session <dir> --note -      # read from stdin

Writes round-N/results.json (scores the page and the student already settled)
and next-request.json, then prints the same summary as status.py, so the usual
follow-up rules, validator checks and fact-check apply. Standard library only.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from server import session_state, write_json_atomic  # noqa: E402
from status import summarize  # noqa: E402


def parse_note(text: str) -> dict:
    start = text.find('{"test_prep"')
    if start < 0:
        raise SystemExit("no test-prep data found in the note (look for {\"test_prep\":...})")
    data, _ = json.JSONDecoder().raw_decode(text[start:])
    if data.get("test_prep") != "next_round":
        raise SystemExit("this isn't a next-round note")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", required=True)
    ap.add_argument("--note", required=True, help="file with the pasted note, or - for stdin")
    a = ap.parse_args()
    session = Path(a.session)
    text = sys.stdin.read() if a.note == "-" else Path(a.note).read_text(encoding="utf-8")
    note = parse_note(text)
    n = int(note["after_round"])
    rdir = session / f"round-{n}"
    quiz = json.loads((rdir / "quiz.json").read_text(encoding="utf-8"))
    qs = {q["id"]: q for q in quiz["questions"]}
    items = []
    for it in note.get("items", []):
        q = qs.get(it.get("id"))
        if not q:
            continue
        items.append({"id": q["id"], "type": q["type"], "topic": q.get("topic"), "concept": q.get("concept"),
                      "response": it.get("answer"), "score": float(it.get("score") or 0),
                      "needs_review": False, "confidence": it.get("confidence")})
    write_json_atomic(rdir / "results.json", {"round": n, "items": items, "source": "standalone note"})
    req = {"after_round": n, "count": max(1, min(200, int(note.get("count") or len(qs))))}
    if note.get("mode") == "review" and note.get("review_concepts"):
        req.update(mode="review", concepts=note["review_concepts"][:50])
    write_json_atomic(session / "next-request.json", req)
    print(json.dumps(summarize(session_state(session)), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
