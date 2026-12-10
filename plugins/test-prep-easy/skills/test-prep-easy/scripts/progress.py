#!/usr/bin/env python3
"""Mastery and spaced review across every session of a course.

    python3 progress.py --root ~/test-prep --course "Biology"     # mastery + what's due
    python3 progress.py --root ~/test-prep --list                 # courses with past sessions

A concept climbs one box (1-5) for each *day* it's answered right without
guessing, and drops to box 0 (due right away) on a miss. Box n comes back
for review BOX_DAYS[n] days after its last attempt. Topic level: box 1 = 40%,
+15% per box, so right on three different days reads 70% ("Ready"). This mirrors mastery() in
assets/engine.js; tests/mastery_vectors.json keeps the two in step.
"""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from server import read_json, session_state  # noqa: E402

BOX_DAYS = [0, 1, 2, 4, 7, 14]
DAY = 86400000


def _ms(stamp):
    if not stamp:
        return 0
    try:
        return int(datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return 0


def final_scores(r):
    """(item, score) pairs, or None if the round isn't fully graded."""
    res = r.get("results")
    if not res:
        return None
    g = ((r.get("grading") or {}).get("questions")) or {}
    out = []
    for it in res.get("items", []):
        if it.get("needs_review"):
            if it["id"] not in g:
                return None
            out.append((it, float(g[it["id"]].get("score", 0))))
        else:
            out.append((it, float(it.get("score") or 0)))
    return out


def mastery(rounds, now_ms=None):
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    attempts = {}
    for r in rounds:
        scored = final_scores(r) if r.get("quiz") else None
        if scored is None:
            continue
        res = r["results"]
        t = _ms(res.get("submitted_at") or res.get("received_at"))
        qs = {q["id"]: q for q in r["quiz"].get("questions", [])}
        for it, s in scored:
            q = qs.get(it["id"])
            if not q or not q.get("concept"):
                continue
            c = attempts.setdefault(q["concept"], {"concept": q["concept"], "topic": q.get("topic") or "", "attempts": []})
            c["attempts"].append((t, s >= 0.999 and it.get("confidence") != "guess"))
    concepts = []
    for c in attempts.values():
        box, last, promo_day = 0, 0, None
        for t, ok in sorted(c["attempts"], key=lambda a: a[0]):
            day = t // DAY
            if not ok:
                box = 0
            elif day != promo_day:
                box, promo_day = min(5, box + 1), day
            last = t
        due = last + BOX_DAYS[box] * DAY
        concepts.append({"concept": c["concept"], "topic": c["topic"], "box": box, "last": last,
                         "due": due, "isDue": due <= now_ms, "attempts": len(c["attempts"])})
    by_topic = {}
    for c in concepts:
        by_topic.setdefault(c["topic"], []).append(c)
    topics = []
    for topic, cs in by_topic.items():
        level = round(sum(0 if c["box"] <= 0 else 40 + 15 * (c["box"] - 1) for c in cs) / len(cs))
        label = "Ready" if level >= 70 else "Getting there" if level >= 40 else "Needs work"
        topics.append({"topic": topic, "level": level, "label": label, "concepts": len(cs)})
    topics.sort(key=lambda x: x["level"])
    due = sorted([c for c in concepts if c["isDue"]], key=lambda c: (c["box"], c["due"]))
    return {"concepts": concepts, "topics": topics, "due": due}


def course_key(s):
    return " ".join(str(s or "").lower().split())


def course_sessions(root, course):
    root = Path(root).expanduser()
    if not root.is_dir():
        return []
    want = course_key(course)
    out = []
    for d in sorted(root.iterdir()):
        meta = read_json(d / "session.json") if d.is_dir() else None
        if meta and course_key(meta.get("course")) == want:
            out.append(d)
    return out


def course_rounds(root, course):
    rounds = []
    for d in course_sessions(root, course):
        rounds += session_state(d)["rounds"]
    return rounds


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default="~/test-prep")
    ap.add_argument("--course")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).expanduser()
    if a.list or not a.course:
        courses = {}
        for d in sorted(root.iterdir()) if root.is_dir() else []:
            meta = read_json(d / "session.json") if d.is_dir() else None
            if meta and meta.get("course"):
                courses.setdefault(meta["course"], []).append(d.name)
        print(json.dumps(courses, indent=2))
        return 0
    m = mastery(course_rounds(root, a.course))
    for c in m["concepts"] + m["due"]:
        c["due_date"] = datetime.fromtimestamp(c["due"] / 1000).strftime("%Y-%m-%d")
    print(json.dumps({"course": a.course, "sessions": [d.name for d in course_sessions(root, a.course)],
                      "topics": m["topics"], "due": m["due"], "concept_count": len(m["concepts"])}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
