/* test-prep teacher exports: A/B versions and a Google Forms script.
   Pure functions, no dependencies; runs in the browser and in node (tests).
   Needs engine.js (TP) for shuffled() and letters. */
(function (root) {
  "use strict";
  const TP = root.TP || (typeof require === "function" ? require("./engine.js") : null);
  const L = TP.L;

  const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const plainPrompt = q => q.type === "inline_choice" ? String(q.prompt).replace(/\{\{\d+\}\}/g, "____") : String(q.prompt || "");
  function passageText(quiz, q) {
    const p = q.passage_ref && quiz.passages && quiz.passages[q.passage_ref];
    return [p ? (p.title ? p.title + "\n\n" : "") + p.text : "", q.passage || ""].filter(Boolean).join("\n\n");
  }
  function tableText(t) { return t && t.rows ? [t.caption, (t.headers || []).join(" | "), ...t.rows.map(r => r.join(" | "))].filter(Boolean).join("\n") : ""; }
  const stem = (quiz, q) => [passageText(quiz, q), tableText(q.table), plainPrompt(q)].filter(Boolean).join("\n\n");
  const html = t => esc(t).replace(/\n/g, "<br/>");

  /* ---------- A/B versions ---------- */
  // Same questions, different question order and choice order. Answer keys follow.
  function variant(quiz, seed) {
    const qs = quiz.questions.map(q => {
      q = JSON.parse(JSON.stringify(q));
      if ((q.type === "mc" || q.type === "multi_select") && !q.keep_order && !/all of the above|none of the above|both [ab]/i.test(q.choices.join(" "))) {
        const p = TP.shuffled(q.choices.length, q.id + "|" + seed);           // p[newPos] = oldIndex
        const inv = []; p.forEach((old, pos) => inv[old] = pos);
        q.choices = p.map(i => q.choices[i]);
        if (q.rationales) q.rationales = p.map(i => q.rationales[i]);
        q.answer = Array.isArray(q.answer) ? q.answer.map(a => inv[a]).sort((a, b) => a - b) : inv[q.answer];
      }
      return q;
    });
    const order = TP.shuffled(qs.length, "order|" + seed).map(i => qs[i]);
    // keep neighbors on different topics where possible (simple greedy)
    const out = [], pool = order.slice();
    while (pool.length) {
      const last = out[out.length - 1];
      let k = pool.findIndex(q => !last || q.topic !== last.topic);
      if (k < 0) k = 0;
      out.push(pool.splice(k, 1)[0]);
    }
    return Object.assign({}, quiz, { questions: out, version: seed });
  }

  function ordinal(n) { return n + (["th", "st", "nd", "rd"][(n % 100 - 20) % 10] || ["th", "st", "nd", "rd"][n % 100] || "th"); }

  /* ---------- Google Forms (Apps Script the teacher pastes once) ---------- */
  function toGoogleForms(quiz) {
    const J = v => JSON.stringify(String(v ?? ""));
    const lines = [], skipped = [];
    const fb = q => q.explanation ? `.setGeneralFeedback(FormApp.createFeedback().setText(${J(q.explanation)}).build())` : "";
    const choiceItem = (kind, title, help, cs, right, q) =>
      `  { const it = form.${kind}().setTitle(${J(title)})${help ? `.setHelpText(${J(help)})` : ""}.setRequired(true).setPoints(1)${fb(q)};\n    it.setChoices([${cs.map((c, i) => `it.createChoice(${J(c)}, ${right.includes(i)})`).join(", ")}]); }`;
    quiz.questions.forEach((q, k) => {
      const n = (k + 1) + ". ", help = [passageText(quiz, q), tableText(q.table)].filter(Boolean).join("\n\n");
      switch (q.type) {
        case "mc": lines.push(choiceItem("addMultipleChoiceItem", n + plainPrompt(q), help, q.choices, [q.answer], q)); break;
        case "true_false": lines.push(choiceItem("addMultipleChoiceItem", n + plainPrompt(q), help, ["True", "False"], [q.answer ? 0 : 1], q)); break;
        case "multi_select": lines.push(choiceItem("addCheckboxItem", n + plainPrompt(q), help, q.choices, q.answer, q)); break;
        case "two_part":
          lines.push(choiceItem("addMultipleChoiceItem", n + "Part A. " + q.part_a.prompt, help, q.part_a.choices, [q.part_a.answer], q));
          lines.push(choiceItem(Array.isArray(q.part_b.answer) ? "addCheckboxItem" : "addMultipleChoiceItem", n + "Part B. " + q.part_b.prompt, "", q.part_b.choices, [].concat(q.part_b.answer), q)); break;
        case "inline_choice":
          q.blanks.forEach((b, j) => lines.push(choiceItem("addListItem", n + plainPrompt(q) + " (blank " + (j + 1) + ")", help, b.options, [b.answer], q))); break;
        case "matching": q.left.forEach((l, i) => lines.push(choiceItem("addListItem", n + plainPrompt(q) + " — " + l, help, q.right, [q.answer[i]], q))); break;
        case "classify": q.items.forEach(it => lines.push(choiceItem("addListItem", n + plainPrompt(q) + " — " + it.text, help, q.categories, [it.category], q))); break;
        case "ordering": q.items.forEach((t, i) => lines.push(choiceItem("addListItem", n + plainPrompt(q) + " — " + t, help, q.items.map((_, j) => ordinal(j + 1)), [i], q))); break;
        case "fill_blank": case "numeric":
          lines.push(`  form.addTextItem().setTitle(${J(n + plainPrompt(q) + (q.unit ? " (" + q.unit + ")" : ""))})${help ? `.setHelpText(${J(help)})` : ""}.setRequired(true).setPoints(1)${fb(q)};  // grade by hand. Answer: ${String(q.type === "numeric" ? q.answer : (q.answers || [])[0]).replace(/\n/g, " ")}`); break;
        case "short_answer":
          lines.push(`  form.addParagraphTextItem().setTitle(${J(n + plainPrompt(q))})${help ? `.setHelpText(${J(help)})` : ""}.setRequired(true).setPoints(${q.points || 2})${fb(q)};  // grade by hand`); break;
        default: skipped.push({ n: k + 1, type: q.type });
      }
    });
    const script = `// Builds this quiz as a self-grading Google Form. Made with test-prep.
// 1. Go to https://script.google.com and click "New project".
// 2. Delete what's there, paste all of this, and click Run (▶).
// 3. Allow access when Google asks. The form's links appear under "Execution log".
function buildQuiz() {
  const form = FormApp.create(${J(quiz.title || "Practice quiz")});
  form.setIsQuiz(true).setCollectEmail(false)${quiz.instructions ? `.setDescription(${J(quiz.instructions)})` : ""};
${lines.join("\n")}
  Logger.log("Edit: " + form.getEditUrl());
  Logger.log("Share with students: " + form.getPublishedUrl());
}
`;
    return { name: "google-forms-script.gs", text: script, skipped, count: lines.length };
  }

  const api = { variant, toGoogleForms, ordinal };
  root.TPX = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
