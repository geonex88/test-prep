// Tests for skills/test-prep/assets/engine.js. Run: node --test tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const T = require("../skills/test-prep/assets/engine.js");
const quiz = require("../skills/test-prep/assets/example/round-1/quiz.json");
const Q = Object.fromEntries(quiz.questions.map(q => [q.type, q]));

test("example quiz covers all 11 question types", () => {
  assert.equal(Object.keys(Q).length, 11);
});

test("label diagram: partial credit per spot", () => {
  const q = {id:"d", type:"label_diagram", markers:[{x:1,y:1},{x:2,y:2},{x:3,y:3}], labels:["A","B","C","D"], answer:[0,1,2]};
  assert.equal(T.grade(q, [0,1,2]).score, 1);
  assert.equal(Math.round(T.grade(q, [0,3,2]).score*100), 67);
  assert.equal(T.grade(q, null).score, 0);
  assert.deepEqual(T.answerText(q), ["1  →  A","2  →  B","3  →  C"]);
});

test("blank answers score 0 without review", () => {
  for (const q of quiz.questions) {
    if (q.type === "ordering") continue;
    const g = T.grade(q, null);
    assert.equal(g.score, 0, q.type);
    assert.ok(!g.needs_review, q.type);
  }
});

test("multiple choice and true/false", () => {
  assert.equal(T.grade(Q.mc, Q.mc.answer).score, 1);
  assert.equal(T.grade(Q.mc, (Q.mc.answer + 1) % 4).score, 0);
  assert.equal(T.grade(Q.true_false, Q.true_false.answer).score, 1);
  assert.equal(T.grade(Q.true_false, !Q.true_false.answer).score, 0);
});

test("select all that apply is all-or-nothing and order-free", () => {
  const q = Q.multi_select;
  assert.equal(T.grade(q, [...q.answer].reverse()).score, 1);
  assert.equal(T.grade(q, q.answer.slice(1)).score, 0);
  assert.equal(T.grade(q, [...q.answer, 1]).score, 0);
});

test("fill in the blank: accepted variants pass, others go to Claude unless strict", () => {
  const q = Q.fill_blank;
  assert.equal(T.grade(q, ["  Plasma   Membrane. "]).score, 1);
  const g = T.grade(q, ["cell membrain"]);
  assert.equal(g.score, null);
  assert.ok(g.needs_review);
  assert.equal(T.grade({ ...q, strict: true }, ["cell membrain"]).score, 0);
});

test("partial credit for matching, classify, ordering and inline choice", () => {
  assert.equal(T.grade(Q.matching, Q.matching.answer).score, 1);
  const m = [...Q.matching.answer]; m[0] = 3;
  assert.ok(Math.abs(T.grade(Q.matching, m).score - 2 / 3) < 1e-9);
  const c = Q.classify.items.map(i => i.category); c[1] = 0;
  assert.ok(Math.abs(T.grade(Q.classify, c).score - 2 / 3) < 1e-9);
  assert.equal(T.grade(Q.ordering, [0, 1, 2, 3]).score, 1);
  assert.equal(T.grade(Q.ordering, [1, 0, 2, 3]).score, 0.5);
  assert.equal(T.grade(Q.inline_choice, [0, 0]).score, 0.5);
});

test("numeric accepts commas, fractions, units and tolerance", () => {
  const q = { type: "numeric", answer: 1200, tolerance: 0 };
  assert.equal(T.grade(q, "1,200").score, 1);
  assert.equal(T.grade(q, "1200 mph").score, 1);
  assert.equal(T.grade({ type: "numeric", answer: 0.75 }, "3/4").score, 1);
  assert.equal(T.grade({ type: "numeric", answer: 9.8, tolerance: 0.1 }, "9.75").score, 1);
  assert.equal(T.grade(q, "abc").score, 0);
});

test("two-part needs both parts", () => {
  const q = Q.two_part;
  assert.equal(T.grade(q, { a: q.part_a.answer, b: q.part_b.answer }).score, 1);
  const g = T.grade(q, { a: q.part_a.answer, b: (q.part_b.answer + 1) % 4 });
  assert.equal(g.score, 0);
  assert.deepEqual(g.parts, { a: true, b: false });
});

test("short answer always goes to Claude", () => {
  assert.ok(T.grade(Q.short_answer, "some answer").needs_review);
});

test("shuffled is deterministic and never the original order", () => {
  for (const n of [2, 3, 4, 7]) {
    const a = T.shuffled(n, "seed-" + n);
    assert.deepEqual(a, T.shuffled(n, "seed-" + n));
    assert.deepEqual([...a].sort(), [...Array(n).keys()]);
    assert.ok(a.some((v, i) => v !== i));
  }
});

test("totals merge page scores with Claude's grading", () => {
  const r = {
    quiz: { questions: [{ id: "a" }, { id: "b", points: 2 }, { id: "c" }] },
    results: { items: [{ id: "a", score: 1 }, { id: "b", score: 0.5 }, { id: "c", needs_review: true, score: null }] },
    grading: null,
  };
  assert.equal(T.isComplete(r), false);
  r.grading = { questions: { c: { score: 1, feedback: "ok" } } };
  assert.equal(T.isComplete(r), true);
  assert.deepEqual(T.totals(r), { earned: 3, possible: 4, percent: 75 });
});

test("answer and response text exist for every type", () => {
  for (const q of quiz.questions) {
    assert.ok(T.asText(T.answerText(q)).length > 0, q.type);
    assert.ok(T.asText(T.responseText(q, null)).length > 0, q.type);
  }
});

test("letter grades", () => {
  assert.deepEqual([95, 85, 75, 65, 10].map(T.letterGrade), ["A", "B", "C", "D", "F"]);
});

test("confidence buckets and weak spots", () => {
  assert.equal(T.confidenceBucket(1, "sure"), "knew");
  assert.equal(T.confidenceBucket(1, "guess"), "lucky");
  assert.equal(T.confidenceBucket(1, "unsure"), "lucky");
  assert.equal(T.confidenceBucket(0, "sure"), "confident_miss");
  assert.equal(T.confidenceBucket(0.5, "guess"), "gap");
  assert.equal(T.confidenceBucket(1, null), null);
  assert.ok(T.isWeak({ score: 1, confidence: "guess" }));
  assert.ok(!T.isWeak({ score: 1, confidence: "unsure" }));
  assert.ok(T.isWeak({ score: 0.5, confidence: "sure" }));
});

test("mastery matches the shared vectors (also checked in Python)", () => {
  const v = require("./mastery_vectors.json");
  const m = T.mastery(v.rounds, Date.parse(v.now));
  const by = Object.fromEntries(m.concepts.map(c => [c.concept, c]));
  for (const [k, e] of Object.entries(v.expected)) {
    assert.equal(by[k].box, e.box, k);
    assert.equal(by[k].isDue, e.isDue, k);
  }
  for (const k of v.expected_missing) assert.ok(!by[k], k);
  assert.equal(by.B.due, Date.parse("2026-01-03T15:00:00Z") + 2 * 86400000);
});

const X = require("../skills/test-prep/assets/exports.js");

test("A/B version keeps answers pointing at the same choice text", () => {
  const b = X.variant(quiz, "B");
  assert.equal(b.questions.length, quiz.questions.length);
  for (const q of b.questions) {
    const orig = quiz.questions.find(o => o.id === q.id);
    if (q.type === "mc") assert.equal(q.choices[q.answer], orig.choices[orig.answer]);
    if (q.type === "multi_select") assert.deepEqual(q.answer.map(i => q.choices[i]).sort(), orig.answer.map(i => orig.choices[i]).sort());
  }
  assert.notDeepEqual(b.questions.map(q => q.id), X.variant(quiz, "A").questions.map(q => q.id));
});

test("exports cover the example quiz", () => {
  const qti = X.toQTI(quiz), k = X.toKahoot(quiz), g = X.toGoogleForms(quiz);
  assert.ok(qti.bytes[0] === 0x50 && qti.bytes[1] === 0x4b, "zip signature");
  assert.ok(qti.count >= 10, "most question types become QTI items");
  assert.ok(k.count >= 2 && k.skipped.length > 0);
  assert.match(g.text, /setIsQuiz\(true\)/);
  new Function(g.text);  // the Apps Script must at least parse as JavaScript
  assert.equal(X.ordinal(1) + X.ordinal(2) + X.ordinal(3) + X.ordinal(11) + X.ordinal(22), "1st2nd3rd11th22nd");
});
