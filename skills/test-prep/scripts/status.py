#!/usr/bin/env python3
"""Tell Claude what the student is doing and what Claude needs to do next.

    python3 status.py --session DIR            # print the current status as JSON
    python3 status.py --session DIR --wait     # block until Claude has something to do

Phases of the latest round:
    no_quiz         no round written yet                  -> write round-1/quiz.json
    taking          quiz is open, not submitted yet       -> wait
    needs_grading   submitted; written answers need you  -> write round-N/grading.json
    graded          fully graded                          -> wait (student may ask for more)
    next_requested  student clicked "make another round"  -> write round-(N+1)/quiz.json

--wait returns as soon as the phase is needs_grading or next_requested
(or no_quiz never changes; it only waits on the student). Exit code 0 means
there is work; 3 means it timed out.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from server import read_json, session_state  # noqa: E402


def item_score(item, grading):
    if item.get("needs_review"):
        g = ((grading or {}).get("questions") or {}).get(item["id"])
        return None if g is None else float(g.get("score", 0))
    return float(item.get("score") or 0)


def summarize(state):
    rounds = state["rounds"]
    if not rounds:
        return {"phase": "no_quiz"}
    r = rounds[-1]
    n, quiz, results, grading = r["round"], r["quiz"], r["results"], r["grading"]
    out = {"round": n, "question_count": len(quiz.get("questions", []))}
    if not results:
        out["phase"] = "taking"
        return out

    qs = {q["id"]: q for q in quiz.get("questions", [])}
    items = results.get("items", [])
    pending = [i for i in items if i.get("needs_review") and item_score(i, grading) is None]
    if pending:
        out["phase"] = "needs_grading"
        out["grading_file"] = f"round-{n}/grading.json"
        out["to_grade"] = [{
            "id": i["id"],
            "type": i.get("type"),
            "prompt": qs.get(i["id"], {}).get("prompt"),
            "student_response": i.get("response"),
            "accepted_answers": qs.get(i["id"], {}).get("answers"),
            "model_answer": qs.get(i["id"], {}).get("model_answer"),
            "key_points": qs.get(i["id"], {}).get("key_points"),
        } for i in pending]
        return out

    earned = possible = 0.0
    missed, right = [], []
    for i in items:
        q = qs.get(i["id"], {})
        pts = float(q.get("points", 1))
        s = item_score(i, grading) or 0.0
        earned += s * pts
        possible += pts
        conf = i.get("confidence")
        row = {"id": i["id"], "topic": q.get("topic"), "concept": q.get("concept"),
               "type": q.get("type"), "angle": q.get("angle"), "prompt": q.get("prompt"),
               "student_response": i.get("response"), "score": round(s, 2), "confidence": conf}
        if s < 0.999 and conf == "sure":
            row["confident_miss"] = True  # likely a misconception: aim a distractor at it
        if s >= 0.999 and conf == "guess":
            row["lucky_guess"] = True     # right by luck: treat as missed
        (right if s >= 0.999 and conf != "guess" else missed).append(row)
    out["percent"] = round(100 * earned / possible, 1) if possible else 0
    out["missed"] = missed
    out["correct"] = [{"id": x["id"], "topic": x["topic"], "concept": x["concept"],
                       "shaky": x["confidence"] == "unsure"} for x in right]

    nr = state.get("next_request")
    if nr and int(nr.get("after_round", -1)) == n:
        out["phase"] = "next_requested"
        out["next_round"] = n + 1
        out["requested_count"] = nr.get("count")
        out["write_to"] = f"round-{n + 1}/quiz.draft.json"  # rename to quiz.json once it validates
        if nr.get("mode") == "review":
            out["mode"] = "review"           # spaced review: ask about exactly these concepts
            out["review_concepts"] = nr.get("concepts", [])
    else:
        out["phase"] = "graded"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", required=True)
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--timeout", type=int, default=3 * 3600, help="seconds (default 3 hours)")
    a = ap.parse_args()
    session = Path(a.session).expanduser().resolve()

    deadline = time.time() + a.timeout
    while True:
        s = summarize(session_state(session))
        if not a.wait or s["phase"] in ("needs_grading", "next_requested"):
            print(json.dumps(s, indent=2, ensure_ascii=False))
            return 0
        if time.time() > deadline:
            s["timed_out"] = True
            print(json.dumps(s, indent=2, ensure_ascii=False))
            return 3
        time.sleep(2)


if __name__ == "__main__":
    sys.exit(main())
