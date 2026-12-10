#!/usr/bin/env python3
"""Check a quiz.json before the student sees it, and mix up the topic order.

    python3 validate_quiz.py SESSION/round-N/quiz.json             # check only
    python3 validate_quiz.py SESSION/round-N/quiz.json --fix-order # also reorder, then check

Errors (exit 1) mean the page would break or a question can't be graded:
missing fields, answer indexes out of range, duplicate choices, no source,
wording copied from an earlier round, topics bunched together.
Warnings are worth a look but don't block: hard reading level, answer letters
lopsided, "all of the above" choices.

--fix-order shuffles the questions so that no two neighbors share a topic
when the mix allows it (and never the same concept), which forces the student
to switch between topics the way a real test does.
"""
import argparse
import difflib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

SESSION_DIR = None  # set in main() so image paths can be checked

TYPES = {"mc", "multi_select", "true_false", "fill_blank", "inline_choice", "matching",
         "ordering", "classify", "numeric", "short_answer", "two_part", "label_diagram"}
LEVEL_GRADE = {"elementary": 4, "middle": 7, "high": 10, "college": 13, "adult": 12}


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", str(s or "").lower())).strip()


def syllables(word):
    w = word.lower()
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def reading_grade(text):
    """Flesch-Kincaid grade level. Rough, but good enough to flag a wordy question."""
    text = re.sub(r"_{2,}|\{\{\d+\}\}", " blank ", str(text or ""))
    words = re.findall(r"[A-Za-z]+", text)
    if len(words) < 8:
        return None
    sentences = max(1, len(re.findall(r"[.!?]+", text)))
    syl = sum(syllables(w) for w in words)
    return 0.39 * len(words) / sentences + 11.8 * syl / len(words) - 15.59


def all_text(q):
    parts = [q.get("prompt", "")]
    for k in ("part_a", "part_b"):
        if isinstance(q.get(k), dict):
            parts.append(q[k].get("prompt", ""))
    return " ".join(p for p in parts if p)


def check_question(q, i, errors, warnings):
    where = f"question {i + 1} ({q.get('id', 'no id')})"
    def err(msg): errors.append(f"{where}: {msg}")
    def warn(msg): warnings.append(f"{where}: {msg}")

    t = q.get("type")
    if t not in TYPES:
        return err(f"unknown type {t!r}; use one of {sorted(TYPES)}")
    for f in ("id", "topic", "concept", "explanation"):
        if not q.get(f):
            err(f"missing '{f}'")
    if t != "two_part" and not q.get("prompt"):
        err("missing 'prompt'")

    srcs = q.get("sources") or ([q["source"]] if q.get("source") else [])
    if not srcs:
        err("missing 'source' (every question needs one)")
    for s in srcs:
        if not isinstance(s, dict) or not s.get("title"):
            err("each source needs a 'title'")
        elif s.get("type") != "student_material" and not str(s.get("url", "")).startswith("http"):
            err(f"source {s.get('title')!r} needs an http(s) 'url' (or type 'student_material')")

    def choices_ok(obj, key="choices", lo=2):
        ch = obj.get(key)
        if not isinstance(ch, list) or len(ch) < lo:
            err(f"'{key}' needs at least {lo} items")
            return []
        if len({norm(c) for c in ch}) != len(ch):
            err(f"'{key}' has duplicate items")
        if any(re.search(r"\b(all|none) of the above\b", str(c), re.I) for c in ch):
            warn("avoid 'all/none of the above'; write a real choice instead")
        return ch

    def idx_ok(v, n, label="answer"):
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v < n:
            err(f"'{label}' must be a choice index from 0 to {n - 1}")
            return False
        return True

    math = re.compile(r"\\\(|\$\$")
    dropdown_text = (q.get("right") or []) + (q.get("categories") or []) + \
        [o for b in (q.get("blanks") or []) if isinstance(b, dict) for o in (b.get("options") or [])]
    if any(math.search(str(x)) for x in dropdown_text):
        warn("math in a drop-down (matching right side, classify groups, inline choices) can't be formatted; use plain text there")
    tb = q.get("table")
    if tb is not None and (not isinstance(tb, dict) or not isinstance(tb.get("rows"), list)
                           or not all(isinstance(r, list) for r in tb["rows"])):
        err("'table' needs 'rows' as a list of lists (plus optional 'headers' and 'caption')")

    if t == "mc":
        ch = choices_ok(q)
        if ch:
            idx_ok(q.get("answer"), len(ch))
            r = q.get("rationales")
            if r is not None and (not isinstance(r, list) or len(r) != len(ch)):
                err("'rationales' must have one entry per choice")
    elif t == "multi_select":
        ch = choices_ok(q, lo=3)
        a = q.get("answer")
        if not isinstance(a, list) or not a:
            err("'answer' must be a list of choice indexes")
        elif ch:
            for v in a:
                idx_ok(v, len(ch))
            if len(set(a)) != len(a):
                err("'answer' repeats an index")
    elif t == "true_false":
        if not isinstance(q.get("answer"), bool):
            err("'answer' must be true or false")
    elif t == "fill_blank":
        blanks = len(re.findall(r"_{3,}", q.get("prompt", "")))
        a = q.get("answers")
        if blanks == 0:
            err("prompt needs a blank written as ___ (three or more underscores)")
        if not isinstance(a, list) or len(a) != blanks or not all(isinstance(x, list) and x for x in a):
            err(f"'answers' must be a list of {blanks} lists of accepted answers")
    elif t == "inline_choice":
        slots = re.findall(r"\{\{(\d+)\}\}", q.get("prompt", ""))
        b = q.get("blanks")
        if not slots:
            err("prompt needs {{0}}, {{1}}... where the drop-downs go")
        if not isinstance(b, list) or len(b) != len(slots):
            err(f"'blanks' must have {len(slots)} entries")
        else:
            for j, bl in enumerate(b):
                ch = choices_ok(bl, "options")
                if ch:
                    idx_ok(bl.get("answer"), len(ch), f"blanks[{j}].answer")
    elif t == "label_diagram":
        img, markers, labels, a = q.get("image") or {}, q.get("markers"), q.get("labels"), q.get("answer")
        src = str(img.get("src", ""))
        if not src.startswith("media/") or ".." in src:
            err("'image.src' must be a file under the session's media/ folder, like media/cell.png")
        elif SESSION_DIR and not (SESSION_DIR / src).is_file():
            err(f"image file {src} not found in the session folder")
        if not img.get("alt"):
            err("'image.alt' needs a short description of the picture (for screen readers and read-aloud)")
        if not (img.get("credit") and str(img.get("url", "")).startswith("http")):
            err("'image' needs 'credit' (who made it + license) and 'url' (where it came from)")
        if not isinstance(markers, list) or len(markers) < 2:
            err("'markers' needs 2+ spots like {\"x\": 40, \"y\": 25} (percent of width/height)")
        else:
            for m in markers:
                if not (isinstance(m, dict) and all(isinstance(m.get(k), (int, float)) and 0 <= m[k] <= 100 for k in ("x", "y"))):
                    err("each marker needs x and y between 0 and 100")
                    break
            if not isinstance(labels, list) or len(labels) < len(markers):
                err("'labels' needs at least one label per marker (extra labels make good distractors)")
            elif not isinstance(a, list) or len(a) != len(markers):
                err("'answer' needs one label index per marker")
            else:
                for v in a:
                    idx_ok(v, len(labels))
    elif t == "matching":
        left, right, a = q.get("left"), q.get("right"), q.get("answer")
        if not isinstance(left, list) or len(left) < 2 or not isinstance(right, list) or len(right) < len(left or []):
            err("'left' needs 2+ items and 'right' at least as many")
        elif not isinstance(a, list) or len(a) != len(left):
            err("'answer' needs one right-side index per left item")
        else:
            for v in a:
                idx_ok(v, len(right))
            if len(set(norm(x) for x in right)) != len(right):
                err("'right' has duplicate items")
    elif t == "ordering":
        it = q.get("items")
        if not isinstance(it, list) or len(it) < 3:
            err("'items' needs 3+ entries, listed in the correct order")
    elif t == "classify":
        cats, it = q.get("categories"), q.get("items")
        if not isinstance(cats, list) or len(cats) < 2:
            err("'categories' needs 2+ entries")
        elif not isinstance(it, list) or len(it) < 3:
            err("'items' needs 3+ entries like {\"text\": ..., \"category\": 0}")
        else:
            for x in it:
                if not isinstance(x, dict) or not x.get("text"):
                    err("each item needs 'text'")
                else:
                    idx_ok(x.get("category"), len(cats), "item category")
    elif t == "numeric":
        if not isinstance(q.get("answer"), (int, float)) or isinstance(q.get("answer"), bool):
            err("'answer' must be a number")
        if q.get("tolerance") is not None and not isinstance(q.get("tolerance"), (int, float)):
            err("'tolerance' must be a number")
    elif t == "short_answer":
        if not q.get("model_answer"):
            err("missing 'model_answer'")
        if not q.get("key_points"):
            err("missing 'key_points' (what a full-credit answer must include)")
    elif t == "two_part":
        for part in ("part_a", "part_b"):
            p = q.get(part)
            if not isinstance(p, dict) or not p.get("prompt"):
                err(f"'{part}' needs a 'prompt'")
                continue
            ch = choices_ok(p)
            a = p.get("answer")
            if ch:
                if isinstance(a, list):
                    for v in a:
                        idx_ok(v, len(ch), f"{part}.answer")
                else:
                    idx_ok(a, len(ch), f"{part}.answer")


PASSAGE_WORDS = {"elementary": 600, "middle": 900, "high": 1200, "college": 1500, "adult": 1500}


def check_passages(quiz, errors, warnings):
    ps = quiz.get("passages") or {}
    if not isinstance(ps, dict):
        errors.append("'passages' must be an object of id -> passage")
        return
    for pid, p in ps.items():
        if not isinstance(p, dict) or not p.get("text"):
            errors.append(f"passage {pid}: needs 'text'")
            continue
        src = p.get("source") or {}
        if not src.get("title") or (src.get("type") != "student_material" and not str(src.get("url", "")).startswith("http")):
            errors.append(f"passage {pid}: needs a 'source' with title and url (public-domain text, see references/passages.md)")
        words = len(str(p["text"]).split())
        cap = PASSAGE_WORDS.get(str(quiz.get("reading_level", "")).lower())
        if isinstance(quiz.get("grade"), int):
            g = quiz["grade"]
            cap = 150 if g <= 2 else 600 if g <= 5 else 900 if g <= 8 else 1200
        if cap and words > cap:
            warnings.append(f"passage {pid}: {words} words is long for this level (about {cap} max)")
    used = set()
    for q in quiz.get("questions", []):
        ref = q.get("passage_ref")
        if ref:
            used.add(ref)
            if ref not in ps:
                errors.append(f"{q.get('id')}: passage_ref {ref!r} isn't in 'passages'")
    for pid in set(ps) - used:
        warnings.append(f"passage {pid} has no questions")


def check_order(qs, errors):
    topics = [q.get("topic") for q in qs]
    counts = Counter(topics)
    if len(counts) < 2:
        return
    # same concept back to back is never OK
    for i in range(1, len(qs)):
        if qs[i].get("concept") and qs[i].get("concept") == qs[i - 1].get("concept"):
            errors.append(f"questions {i} and {i + 1} test the same concept back to back; run with --fix-order")
            return
    # same topic back to back is only OK when one topic outnumbers the rest
    biggest = counts.most_common(1)[0][1]
    avoidable = biggest <= (len(qs) - biggest) + 1
    adjacent = sum(1 for i in range(1, len(topics)) if topics[i] == topics[i - 1])
    if avoidable and adjacent:
        errors.append(f"{adjacent} pair(s) of neighboring questions share a topic; run with --fix-order to mix topics")


def adjacent_topics(qs):
    return sum(1 for i in range(1, len(qs)) if qs[i].get("topic") == qs[i - 1].get("topic"))


def interleave(qs, seed):
    """Random order with topics spread out. Tries loose random orders first,
    then falls back to strict 'biggest topic first', which always spreads as
    well as the mix allows."""
    rng = random.Random(seed)
    best = None
    for attempt in range(60):
        order = _greedy(qs, rng, loose=attempt < 59)
        if best is None or adjacent_topics(order) < adjacent_topics(best):
            best = order
        if adjacent_topics(best) == 0:
            break
    return best


def _greedy(qs, rng, loose):
    by_topic = {}
    for q in qs:
        by_topic.setdefault(q.get("topic"), []).append(q)
    for lst in by_topic.values():
        rng.shuffle(lst)
    out, prev_topic, prev_concept = [], object(), object()
    while any(by_topic.values()):
        live = [t for t, l in by_topic.items() if l]
        # prefer topics that differ from the previous one, biggest first so none get stranded
        options = [t for t in live if t != prev_topic] or live
        top = max(len(by_topic[t]) for t in options)
        pool = [t for t in options if len(by_topic[t]) >= (top - 1 if loose else top)]
        t = rng.choice(pool)
        lst = by_topic[t]
        pick = next((k for k, q in enumerate(lst) if q.get("concept") != prev_concept), 0)
        q = lst.pop(pick)
        out.append(q)
        prev_topic, prev_concept = t, q.get("concept")
    return out


def previous_prompts(quiz_path, this_round):
    session = Path(quiz_path).resolve().parent.parent
    seen = []
    for d in sorted(session.glob("round-*")):
        m = re.fullmatch(r"round-(\d+)", d.name)
        if not m or int(m.group(1)) >= this_round:
            continue
        try:
            old = json.loads((d / "quiz.json").read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            continue
        seen += [(int(m.group(1)), q.get("id"), norm(all_text(q))) for q in old.get("questions", [])]
    return seen


def check_followup(quiz, path, errors, warnings):
    """Round 2+: the round must answer the student's request and their misses."""
    session = Path(path).resolve().parent.parent
    rnd, qs = quiz["round"], quiz["questions"]
    prev_dir = session / f"round-{rnd - 1}"
    try:
        prev = json.loads((prev_dir / "quiz.json").read_text(encoding="utf-8"))
        results = json.loads((prev_dir / "results.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        warnings.append(f"no graded round {rnd - 1} found next to this file; skipped follow-up checks")
        return
    try:
        grading = json.loads((prev_dir / "grading.json").read_text(encoding="utf-8")).get("questions", {})
    except (FileNotFoundError, json.JSONDecodeError):
        grading = {}
    pq = {q["id"]: q for q in prev.get("questions", [])}
    missed, right = set(), set()
    for it in results.get("items", []):
        s = grading.get(it["id"], {}).get("score") if it.get("needs_review") else it.get("score")
        c = pq.get(it["id"], {}).get("concept")
        if c:
            ok = (s or 0) >= 0.999 and it.get("confidence") != "guess"  # a lucky guess counts as missed
            (right if ok else missed).add(c)
    right -= missed

    req = {}
    try:
        req = json.loads((session / "next-request.json").read_text(encoding="utf-8"))
        if int(req.get("after_round", -1)) != rnd - 1:
            req = {}
    except (FileNotFoundError, json.JSONDecodeError, ValueError):
        pass
    if req and len(qs) != int(req.get("count", len(qs))):
        errors.append(f"the student asked for {req['count']} questions; this round has {len(qs)}")

    concepts = [q.get("concept") for q in qs]
    if req.get("mode") == "review":
        # spaced review: cover exactly the concepts that came due
        missing = sorted(set(req.get("concepts", [])) - set(concepts))
        if missing and len(qs) >= len(req.get("concepts", [])):
            errors.append(f"review concepts with no question: {missing}")
        missed, right = set(), set()
    uncovered = sorted(missed - set(concepts))
    if uncovered and len(qs) >= len(missed):
        errors.append(f"missed concepts with no question in this round: {uncovered} "
                      "(use the exact concept names from the earlier round)")
    review = sum(1 for c in concepts if c in right)
    want = max(1, round(0.2 * len(qs))) if right else 0
    if review < want and len(qs) - want >= len(missed):
        errors.append(f"only {review} question(s) review concepts the student got right; "
                      f"use at least {want} (about 20%) so they stick")
    for q in qs:
        b = q.get("based_on")
        if not b or not q.get("angle"):
            errors.append(f"{q.get('id')}: follow-up questions need 'based_on' and 'angle'")
            continue
        o = pq.get(b) or {}
        if o and o.get("type") == q.get("type") and o.get("angle") == q.get("angle"):
            errors.append(f"{q.get('id')}: same format and angle as {b}; change at least one")


def check_factcheck(qs, path, errors):
    fc_path = Path(path).resolve().parent / "factcheck.json"
    try:
        fc = json.loads(fc_path.read_text(encoding="utf-8")).get("questions", {})
    except (FileNotFoundError, json.JSONDecodeError):
        errors.append(f"no readable {fc_path.name}; run the independent fact-check (references/fact-check.md)")
        return
    for q in qs:
        v = (fc.get(q.get("id")) or {}).get("verdict")
        if v != "confirmed":
            errors.append(f"{q.get('id')}: fact-check verdict is {v or 'missing'}; fix it and re-check")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("quiz")
    ap.add_argument("--fix-order", action="store_true")
    ap.add_argument("--require-factcheck", action="store_true",
                    help="fail unless factcheck.json beside the quiz confirms every question")
    a = ap.parse_args()

    path = Path(a.quiz)
    global SESSION_DIR
    SESSION_DIR = path.resolve().parent.parent  # <session>/round-N/quiz.json
    try:
        quiz = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot read {path}: {e}")
        return 1

    errors, warnings = [], []
    qs = quiz.get("questions")
    if not isinstance(qs, list) or not qs:
        print("ERROR: quiz needs a non-empty 'questions' list")
        return 1
    if len(qs) > 200:
        errors.append(f"{len(qs)} questions; the limit is 200")
    rnd = quiz.get("round")
    if not isinstance(rnd, int):
        errors.append("quiz needs an integer 'round'")
        rnd = 1
    ids = [q.get("id") for q in qs]
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        errors.append(f"duplicate ids: {dup}")

    if a.fix_order:
        qs = interleave(qs, f"{quiz.get('title', '')}-{rnd}")
        quiz["questions"] = qs
        path.write_text(json.dumps(quiz, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Reordered {len(qs)} questions so topics are mixed.")

    for i, q in enumerate(qs):
        check_question(q, i, errors, warnings)
    check_passages(quiz, errors, warnings)
    check_order(qs, errors)

    if rnd >= 2:
        check_followup(quiz, path, errors, warnings)
    if a.require_factcheck:
        check_factcheck(qs, path, errors)

    # copied wording from an earlier round
    prev = previous_prompts(path, rnd)
    for q in qs:
        mine = norm(all_text(q))
        for r, oid, old in prev:
            if mine and old and difflib.SequenceMatcher(None, mine, old).ratio() >= 0.8:
                errors.append(f"{q.get('id')}: wording is too close to round {r} question {oid}; ask it a new way")
                break

    # answer letter balance for multiple choice
    letters = Counter(q["answer"] for q in qs if q.get("type") == "mc" and isinstance(q.get("answer"), int))
    n_mc = sum(letters.values())
    if n_mc >= 6 and letters.most_common(1)[0][1] / n_mc > 0.4:
        warnings.append(f"multiple-choice answers bunch on one letter {dict(letters)}; spread them out")

    # plain language
    target = LEVEL_GRADE.get(str(quiz.get("reading_level", "")).lower())
    if isinstance(quiz.get("grade"), int):
        target = quiz["grade"]
    if target is not None:
        for q in qs:
            g = reading_grade(all_text(q))
            if g is not None and g > target + 3:
                warnings.append(f"{q.get('id')}: reads at about grade {g:.0f} (target {target}); use shorter sentences and simpler words")

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if errors:
        print(f"\n{len(errors)} error(s). Fix them and run again.")
        return 1
    print(f"OK: {len(qs)} questions, {len(set(q.get('topic') for q in qs))} topics, {len(warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
