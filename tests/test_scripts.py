"""Tests for the skill's Python scripts. Run: python3 -m unittest discover -s tests"""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "test-prep"
SCRIPTS = SKILL / "scripts"
EXAMPLE = SKILL / "assets" / "example"
ROUND2_FIXTURE = SKILL / "evals" / "round-two-rewords-misses" / "files" / "session"
sys.path.insert(0, str(SCRIPTS))

import server  # noqa: E402
import status  # noqa: E402
import validate_quiz  # noqa: E402


def run_validator(path, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / "validate_quiz.py"), str(path), *args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout


class TempSession(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def copy(self, src, name="session"):
        dst = self.tmp / name
        shutil.copytree(src, dst)
        return dst


class ValidatorTests(TempSession):
    def test_example_quiz_is_valid(self):
        code, out = run_validator(EXAMPLE / "round-1" / "quiz.json")
        self.assertEqual(code, 0, out)

    def write_quiz(self, questions, rnd=1):
        d = self.tmp / "s" / f"round-{rnd}"
        d.mkdir(parents=True)
        p = d / "quiz.json"
        p.write_text(json.dumps({"round": rnd, "title": "t", "questions": questions}))
        return p

    def base(self, i, topic="A", **kw):
        q = {"id": f"q{i}", "type": "mc", "topic": topic, "concept": f"c{i}", "prompt": f"Question number {i}?",
             "choices": ["w", "x", "y", "z"], "answer": i % 4, "explanation": "e",
             "source": {"title": "OpenStax", "url": "https://openstax.org/x"}}
        q.update(kw)
        return q

    def test_catches_bad_index_and_missing_source(self):
        q = self.base(1)
        q["answer"] = 9
        del q["source"]
        code, out = run_validator(self.write_quiz([q, self.base(2, "B")]))
        self.assertEqual(code, 1)
        self.assertIn("'answer' must be a choice index", out)
        self.assertIn("missing 'source'", out)

    def test_label_diagram_checks_image_and_spots(self):
        good = self.base(1, "A", type="label_diagram", image={"src": "media/c.svg", "alt": "a cell", "credit": "NASA, public domain",
                         "url": "https://nasa.gov/x"}, markers=[{"x": 10, "y": 10}, {"x": 50, "y": 50}],
                         labels=["a", "b", "c"], answer=[0, 1])
        del good["choices"]
        p = self.write_quiz([good, self.base(2, "B")])
        code, out = run_validator(p)
        self.assertEqual(code, 1)
        self.assertIn("not found in the session folder", out)
        (p.parent.parent / "media").mkdir()
        (p.parent.parent / "media" / "c.svg").write_text('<svg viewBox="0 0 10 10"></svg>')
        code, out = run_validator(p)
        self.assertEqual(code, 0, out)
        bad = dict(good, markers=[{"x": 120, "y": 10}, {"x": 5, "y": 5}], answer=[0])
        p.write_text(json.dumps({"round": 1, "title": "t", "questions": [bad, self.base(2, "B")]}))
        code, out = run_validator(p)
        self.assertEqual(code, 1)
        self.assertIn("x and y between 0 and 100", out)

    def test_fix_order_separates_topics(self):
        qs = [self.base(i, "A") for i in range(4)] + [self.base(i, "B") for i in range(4, 8)]
        p = self.write_quiz(qs)
        code, out = run_validator(p)
        self.assertEqual(code, 1)
        self.assertIn("share a topic", out)
        code, out = run_validator(p, "--fix-order")
        self.assertEqual(code, 0, out)
        topics = [q["topic"] for q in json.loads(p.read_text())["questions"]]
        self.assertTrue(all(a != b for a, b in zip(topics, topics[1:])))

    def test_interleave_never_strands_a_topic(self):
        qs = [self.base(i, t) for i, t in enumerate("AAAAABBBCC")]
        out = validate_quiz.interleave(qs, "seed")
        self.assertEqual(validate_quiz.adjacent_topics(out), 0)
        self.assertEqual(sorted(q["id"] for q in out), sorted(q["id"] for q in qs))


class FollowupTests(TempSession):
    def test_round_two_rules(self):
        s = self.copy(ROUND2_FIXTURE)
        r1 = json.loads((s / "round-1" / "quiz.json").read_text())
        (s / "round-2").mkdir()
        copied = dict(r1["questions"][0], id="r2-q01", based_on=r1["questions"][0]["id"])
        p = s / "round-2" / "quiz.draft.json"
        p.write_text(json.dumps({"round": 2, "title": "t", "questions": [copied]}))
        code, out = run_validator(p)
        self.assertEqual(code, 1)
        self.assertIn("asked for 10 questions", out)
        self.assertIn("too close to round 1", out)
        self.assertIn("same format and angle", out)

    def test_round_two_must_cover_misses_and_review(self):
        s = self.copy(ROUND2_FIXTURE)
        (s / "round-2").mkdir()
        qs = [{"id": f"r2-q{i:02d}", "type": "true_false", "topic": f"T{i % 2}", "concept": f"new idea {i}",
               "prompt": f"Statement number {i} about something new.", "answer": True, "explanation": "e",
               "angle": "apply", "based_on": "r1-q06",
               "source": {"title": "OpenStax", "url": "https://openstax.org/x"}} for i in range(10)]
        p = s / "round-2" / "quiz.draft.json"
        p.write_text(json.dumps({"round": 2, "title": "t", "questions": qs}))
        code, out = run_validator(p)
        self.assertEqual(code, 1)
        self.assertIn("missed concepts with no question", out)
        self.assertIn("review concepts the student got right", out)


class ServerAndStatusTests(TempSession):
    def setUp(self):
        super().setUp()
        self.session = self.copy(EXAMPLE)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(self.session))
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        super().tearDown()

    def get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as r:
            return r.status, r.read()

    def post(self, path, body):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_serves_page_engine_and_state(self):
        self.assertEqual(self.get("/")[0], 200)
        self.assertIn(b"function grade", self.get("/engine.js")[1])
        state = json.loads(self.get("/api/state")[1])
        self.assertEqual(len(state["rounds"]), 1)

    def test_blocks_path_traversal(self):
        for bad in ("/assets/../scripts/server.py", "/assets/%2e%2e/SKILL.md", "/media/../session.json"):
            with self.assertRaises(urllib.error.HTTPError):
                self.get(bad)

    def test_full_loop_phases(self):
        summ = lambda: status.summarize(server.session_state(self.session))
        self.assertEqual(summ()["phase"], "taking")
        items = [{"id": "r1-q04", "type": "fill_blank", "response": ["membrain"], "score": None, "needs_review": True},
                 {"id": "r1-q01", "type": "mc", "response": 1, "score": 0, "needs_review": False, "confidence": "sure"},
                 {"id": "r1-q03", "type": "true_false", "response": False, "score": 1, "needs_review": False, "confidence": "guess"}]
        self.assertEqual(self.post("/api/results", {"round": 1, "items": items}), 200)
        self.assertEqual(self.post("/api/results", {"round": 1, "items": items}), 409)
        s = summ()
        self.assertEqual(s["phase"], "needs_grading")
        self.assertEqual([x["id"] for x in s["to_grade"]], ["r1-q04"])
        (self.session / "round-1" / "grading.json").write_text(json.dumps({"questions": {"r1-q04": {"score": 1}}}))
        s = summ()
        self.assertEqual(s["phase"], "graded")
        self.assertAlmostEqual(s["percent"], 66.7)
        by_id = {m["id"]: m for m in s["missed"]}
        self.assertTrue(by_id["r1-q01"]["confident_miss"])
        self.assertTrue(by_id["r1-q03"]["lucky_guess"])
        self.assertEqual(self.post("/api/next", {"after_round": 1, "count": 7}), 200)
        s = summ()
        self.assertEqual((s["phase"], s["requested_count"]), ("next_requested", 7))




if __name__ == "__main__":
    unittest.main()


class MasteryParityTests(unittest.TestCase):
    def test_python_matches_vectors(self):
        import progress
        v = json.loads((ROOT / "tests" / "mastery_vectors.json").read_text())
        m = progress.mastery(v["rounds"], progress._ms(v["now"]))
        by = {c["concept"]: c for c in m["concepts"]}
        for k, e in v["expected"].items():
            self.assertEqual((by[k]["box"], by[k]["isDue"]), (e["box"], e["isDue"]), k)
        for k in v["expected_missing"]:
            self.assertNotIn(k, by)
        self.assertEqual(by["B"]["due"], progress._ms("2026-01-03T15:00:00Z") + 2 * 86400000)


class StandaloneTests(TempSession):
    """build_artifact.py packs a session into one page; import_note.py reads the note the page makes."""

    def test_build_embeds_quiz_and_inlines_scripts(self):
        sess = self.copy(EXAMPLE)
        out = self.tmp / "out.html"
        p = subprocess.run([sys.executable, str(SCRIPTS / "build_artifact.py"), "--session", str(sess), "--out", str(out)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        html = out.read_text(encoding="utf-8")
        self.assertIn('id="tp-data"', html)
        self.assertNotIn('src="engine.js"', html)
        self.assertNotIn("/assets/exports.js", html)
        self.assertNotIn("/assets/katex", html)
        import re
        blob = re.search(r'<script type="application/json" id="tp-data">(.*?)</script>', html, re.S).group(1)
        data = json.loads(blob)
        self.assertEqual(len(data["rounds"]), 1)
        self.assertEqual(data["rounds"][0]["quiz"]["questions"][0]["id"],
                         json.loads((sess / "round-1" / "quiz.json").read_text())["questions"][0]["id"])

    def test_import_note_writes_results_and_request(self):
        sess = self.copy(EXAMPLE)
        quiz = json.loads((sess / "round-1" / "quiz.json").read_text())
        items = [{"id": q["id"], "score": 1 if i % 2 else 0, "confidence": "sure", "answer": "x"}
                 for i, q in enumerate(quiz["questions"])]
        note = self.tmp / "note.txt"
        note.write_text("Please make my next test-prep round.\nQuestions: 8\n\n" +
                        json.dumps({"test_prep": "next_round", "after_round": 1, "count": 8, "items": items}))
        p = subprocess.run([sys.executable, str(SCRIPTS / "import_note.py"), "--session", str(sess), "--note", str(note)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        summary = json.loads(p.stdout)
        self.assertEqual(summary["phase"], "next_requested")
        self.assertEqual(summary["requested_count"], 8)
        self.assertTrue(summary["missed"])


class SyncTests(unittest.TestCase):
    def test_easy_plugin_copies_are_current(self):
        p = subprocess.run([sys.executable, str(ROOT / "tools" / "sync_easy.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)

