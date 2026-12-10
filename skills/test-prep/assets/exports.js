/* test-prep teacher exports: A/B versions, QTI 1.2 zip (Canvas, Schoology,
   Blackboard, D2L, Moodle), Kahoot spreadsheet (.xlsx), Google Forms script.
   Pure functions, no dependencies; runs in the browser and in node (tests).
   Needs engine.js (TP) for shuffled() and letters. */
(function (root) {
  "use strict";
  const TP = root.TP || (typeof require === "function" ? require("./engine.js") : null);
  const L = TP.L;

  /* ---------- tiny zip writer (stored, no compression) ---------- */
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc32(b) { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  const utf8 = s => new TextEncoder().encode(s);
  function zip(files) {               // files: [{name, data: string|Uint8Array}]
    const parts = [], central = []; let offset = 0;
    const u16 = v => [v & 255, (v >>> 8) & 255], u32 = v => [v & 255, (v >>> 8) & 255, (v >>> 16) & 255, (v >>> 24) & 255];
    for (const f of files) {
      const name = utf8(f.name), data = typeof f.data === "string" ? utf8(f.data) : f.data, crc = crc32(data);
      const common = [...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(0x21), ...u32(crc), ...u32(data.length), ...u32(data.length), ...u16(name.length), ...u16(0)];
      const local = new Uint8Array([...u32(0x04034b50), ...common]);
      parts.push(local, name, data);
      central.push(new Uint8Array([...u32(0x02014b50), ...u16(20), ...common, ...u16(0), ...u16(0), ...u16(0), ...u32(0), ...u32(offset)]), name);
      offset += local.length + name.length + data.length;
    }
    const csize = central.reduce((n, p) => n + p.length, 0);
    const end = new Uint8Array([...u32(0x06054b50), ...u16(0), ...u16(0), ...u16(files.length), ...u16(files.length), ...u32(csize), ...u32(offset), ...u16(0)]);
    const all = [...parts, ...central, end], out = new Uint8Array(all.reduce((n, p) => n + p.length, 0));
    let o = 0; for (const p of all) { out.set(p, o); o += p.length; }
    return out;
  }

  const slug = (t, sep) => String(t || "quiz").toLowerCase().replace(/[^a-z0-9]+/g, sep).slice(0, 40).replace(new RegExp("^\\" + sep + "+|\\" + sep + "+$", "g"), "") || "quiz";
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

  /* ---------- QTI 1.2 (Canvas Classic Quizzes and most LMSs) ---------- */
  function qtiItem(quiz, q, n) {
    const skipped = { reason: null };
    const meta = (type, pts) => `<itemmetadata><qtimetadata><qtimetadatafield><fieldlabel>question_type</fieldlabel><fieldentry>${type}</fieldentry></qtimetadatafield><qtimetadatafield><fieldlabel>points_possible</fieldlabel><fieldentry>${pts}</fieldentry></qtimetadatafield></qtimetadata></itemmetadata>`;
    const mat = t => `<material><mattext texttype="text/html">${esc(html(t))}</mattext></material>`;
    const fb = q.explanation ? `<itemfeedback ident="general_fb"><flow_mat><material><mattext texttype="text/html">${esc(html(q.explanation))}</mattext></material></flow_mat></itemfeedback>` : "";
    const showFb = q.explanation ? `<respcondition continue="Yes"><conditionvar><other/></conditionvar><displayfeedback feedbacktype="Response" linkrefid="general_fb"/></respcondition>` : "";
    const decvar = `<outcomes><decvar maxvalue="100" minvalue="0" varname="SCORE" vartype="Decimal"/></outcomes>`;
    const item = (title, type, body, proc) => `<item ident="${esc(q.id)}${n.suffix || ""}" title="${esc(title)}">${meta(type, q.points || 1)}<presentation>${mat(n.stem ?? stem(quiz, q))}${body}</presentation><resprocessing>${decvar}${showFb}${proc}</resprocessing>${fb}</item>`;
    const choices = (cs) => `<render_choice>${cs.map((c, i) => `<response_label ident="c${i}"><material><mattext texttype="text/plain">${esc(c)}</mattext></material></response_label>`).join("")}</render_choice>`;
    const title = "Question " + n.i;
    switch (q.type) {
      case "mc": case "true_false": {
        const cs = q.type === "true_false" ? ["True", "False"] : q.choices;
        const ans = q.type === "true_false" ? (q.answer ? 0 : 1) : q.answer;
        return item(title, q.type === "true_false" ? "true_false_question" : "multiple_choice_question",
          `<response_lid ident="response1" rcardinality="Single">${choices(cs)}</response_lid>`,
          `<respcondition continue="No"><conditionvar><varequal respident="response1">c${ans}</varequal></conditionvar><setvar action="Set" varname="SCORE">100</setvar></respcondition>`);
      }
      case "multi_select": {
        const conds = q.choices.map((c, i) => q.answer.includes(i) ? `<varequal respident="response1">c${i}</varequal>` : `<not><varequal respident="response1">c${i}</varequal></not>`).join("");
        return item(title, "multiple_answers_question", `<response_lid ident="response1" rcardinality="Multiple">${choices(q.choices)}</response_lid>`,
          `<respcondition continue="No"><conditionvar><and>${conds}</and></conditionvar><setvar action="Set" varname="SCORE">100</setvar></respcondition>`);
      }
      case "fill_blank": {
        const acc = q.answers || [];
        return item(title, "short_answer_question", `<response_str ident="response1" rcardinality="Single"><render_fib><response_label ident="answer1" rshuffle="No"/></render_fib></response_str>`,
          `<respcondition continue="No"><conditionvar>${acc.map(a => `<varequal respident="response1">${esc(a)}</varequal>`).join("")}</conditionvar><setvar action="Set" varname="SCORE">100</setvar></respcondition>`);
      }
      case "numeric": {
        const tol = q.tolerance || 0;
        return item(title + (q.unit ? " (" + q.unit + ")" : ""), "numerical_question", `<response_str ident="response1" rcardinality="Single"><render_fib fibtype="Decimal"><response_label ident="answer1"/></render_fib></response_str>`,
          `<respcondition continue="No"><conditionvar><or><varequal respident="response1">${q.answer}</varequal><and><vargte respident="response1">${q.answer - tol}</vargte><varlte respident="response1">${q.answer + tol}</varlte></and></or></conditionvar><setvar action="Set" varname="SCORE">100</setvar></respcondition>`);
      }
      case "short_answer":
        return item(title, "essay_question", `<response_str ident="response1" rcardinality="Single"><render_fib><response_label ident="answer1" rshuffle="No"/></render_fib></response_str>`, "");
      case "matching": case "classify": case "ordering": {
        // Canvas matching: one drop-down per left item, all sharing the right-side list.
        let left, right, ans;
        if (q.type === "matching") { left = q.left; right = q.right; ans = q.answer; }
        else if (q.type === "classify") { left = q.items.map(i => i.text); right = q.categories; ans = q.items.map(i => i.category); }
        else { left = q.items; right = q.items.map((_, i) => ordinal(i + 1)); ans = q.items.map((_, i) => i); }
        const body = left.map((l, i) => `<response_lid ident="response_${i}"><material><mattext texttype="text/plain">${esc(l)}</mattext></material>${choices(right)}</response_lid>`).join("");
        const per = (100 / left.length).toFixed(2);
        const proc = left.map((l, i) => `<respcondition><conditionvar><varequal respident="response_${i}">c${ans[i]}</varequal></conditionvar><setvar varname="SCORE" action="Add">${per}</setvar></respcondition>`).join("");
        return item(title, "matching_question", body, proc);
      }
      default: return null;   // inline_choice, two_part, label_diagram handled by caller or skipped
    }
  }
  function ordinal(n) { return n + (["th", "st", "nd", "rd"][(n % 100 - 20) % 10] || ["th", "st", "nd", "rd"][n % 100] || "th"); }

  function toQTI(quiz) {
    const id = "testprep_" + slug(quiz.title, "_") + "_r" + (quiz.round || 1);
    const items = [], skipped = [];
    quiz.questions.forEach((q, k) => {
      const n = { i: k + 1 };
      if (q.type === "two_part") {
        const a = Object.assign({}, q, q.part_a, { type: "mc", id: q.id }), b = Object.assign({}, q, q.part_b, { type: Array.isArray(q.part_b.answer) ? "multi_select" : "mc", id: q.id });
        items.push(qtiItem(quiz, a, { i: (k + 1) + " Part A", suffix: "_a" }));
        items.push(qtiItem(quiz, b, { i: (k + 1) + " Part B", suffix: "_b", stem: "Part B. " + q.part_b.prompt }));
      } else if (q.type === "inline_choice") {
        // one drop-down question per blank, sentence shown each time
        q.blanks.forEach((bl, j) => items.push(qtiItem(quiz, Object.assign({}, q, { type: "mc", choices: bl.options, answer: bl.answer }),
          { i: (k + 1) + "." + (j + 1), suffix: "_" + j, stem: stem(quiz, q) + "\n\nBlank " + (j + 1) + ":" })));
      } else {
        const x = qtiItem(quiz, q, n);
        if (x) items.push(x); else skipped.push({ n: k + 1, type: q.type });
      }
    });
    const xml = `<?xml version="1.0" encoding="UTF-8"?>
<questestinterop xmlns="http://www.imsglobal.org/xsd/ims_qtiasiv1p2" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.imsglobal.org/xsd/ims_qtiasiv1p2 http://www.imsglobal.org/xsd/ims_qtiasiv1p2p1.xsd">
<assessment ident="${id}" title="${esc(quiz.title || "Practice test")}"><qtimetadata><qtimetadatafield><fieldlabel>cc_maxattempts</fieldlabel><fieldentry>1</fieldentry></qtimetadatafield></qtimetadata>
<section ident="root_section">${items.join("\n")}</section></assessment></questestinterop>`;
    const manifest = `<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="${id}_manifest" xmlns="http://www.imsglobal.org/xsd/imscp_v1p1" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.imsglobal.org/xsd/imscp_v1p1 http://www.imsglobal.org/xsd/imscp_v1p1.xsd">
<metadata><schema>IMS Content</schema><schemaversion>1.1.3</schemaversion></metadata><organizations/>
<resources><resource identifier="${id}" type="imsqti_xmlv1p2"><file href="${id}/${id}.xml"/></resource></resources></manifest>`;
    return { name: id + ".zip", bytes: zip([{ name: "imsmanifest.xml", data: manifest }, { name: `${id}/${id}.xml`, data: xml }]), skipped, count: items.length };
  }

  /* ---------- Kahoot spreadsheet (.xlsx, Kahoot's template layout) ---------- */
  function toKahoot(quiz, seconds = 30) {
    const rows = [], skipped = [];
    quiz.questions.forEach((q, k) => {
      let text = plainPrompt(q), answers, correct;
      if (q.type === "mc" || q.type === "multi_select") { answers = q.choices; correct = [].concat(q.answer).map(a => a + 1); }
      else if (q.type === "true_false") { answers = ["True", "False"]; correct = [q.answer ? 1 : 2]; }
      else { skipped.push({ n: k + 1, type: q.type, why: "not multiple choice or true/false" }); return; }
      if (q.passage_ref || q.table || q.passage) { skipped.push({ n: k + 1, type: q.type, why: "needs a passage or table" }); return; }
      if (answers.length > 4) { skipped.push({ n: k + 1, type: q.type, why: "more than 4 choices" }); return; }
      if (text.length > 120 || answers.some(a => String(a).length > 75)) { skipped.push({ n: k + 1, type: q.type, why: "too long for Kahoot (120 / 75 characters)" }); return; }
      rows.push([String(rows.length + 1), text, ...answers.concat(["", "", "", ""]).slice(0, 4), String(seconds), correct.join(",")]);
    });
    const head = ["", "Question - max 120 characters", "Answer 1 - max 75 characters", "Answer 2 - max 75 characters", "Answer 3 - max 75 characters", "Answer 4 - max 75 characters", "Time limit (sec) – 5, 10, 20, 30, 60, 90, 120, or 240 secs", "Correct answer(s) - choose at least one"];
    const col = i => "ABCDEFGH"[i];
    const cell = (r, i, v) => v === "" ? "" : /^\d+$/.test(v) && i !== 1 ? `<c r="${col(i)}${r}"><v>${v}</v></c>` : `<c r="${col(i)}${r}" t="inlineStr"><is><t xml:space="preserve">${esc(v)}</t></is></c>`;
    const sheetRows = [[1, ["", (quiz.title || "Quiz") + " (made with test-prep)"]], [8, head], ...rows.map((r, j) => [9 + j, r])]
      .map(([r, vals]) => `<row r="${r}">${vals.map((v, i) => cell(r, i, v)).join("")}</row>`).join("");
    const files = [
      { name: "[Content_Types].xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>` },
      { name: "_rels/.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>` },
      { name: "xl/workbook.xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>` },
      { name: "xl/_rels/workbook.xml.rels", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>` },
      { name: "xl/worksheets/sheet1.xml", data: `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>${sheetRows}</sheetData></worksheet>` },
    ];
    return { name: "kahoot-" + slug(quiz.title, "-") + ".xlsx", bytes: zip(files), skipped, count: rows.length };
  }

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

  const api = { zip, crc32, variant, toQTI, toKahoot, toGoogleForms, ordinal };
  root.TPX = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
