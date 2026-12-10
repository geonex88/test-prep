# Question formats and quiz.json

Read this before writing any `quiz.json`. It has the file layout, every
question type the quiz page can show, and how to write each type well.

Contents
1. quiz.json and session.json layout
2. Fields every question has
3. The 12 question types (menu labels, JSON, writing tips)
4. Writing in plain language
5. Distractors (wrong choices) that teach
6. Which formats fit which level and subject

---

## 1. quiz.json and session.json layout

`<session>/session.json` (write once, at the start):

```json
{
  "id": "2026-12-10-bio-cells",
  "title": "Cell Structure Review",
  "course": "Biology (high school)",
  "level": "high",
  "grade_label": "Grade 9",
  "state": "Texas",
  "standards": "TEKS Biology B.5",
  "topics": ["Organelles", "Cell membrane transport", "Prokaryotes vs. eukaryotes"],
  "formats": ["mc", "fill_blank", "matching", "short_answer"]
}
```

`level` is one of `elementary` (K-5), `middle` (6-8), `high` (9-12),
`college`, `adult` (certifications, licenses, civics, GED). The validator
uses it, or an integer `grade` in quiz.json, to check reading level.

`<session>/round-N/quiz.json`:

```json
{
  "round": 1,
  "title": "Cell Structure Review",
  "grade": 9,
  "instructions": "Answer every question. Blank answers count as wrong.",
  "settings": { "timer_minutes": null },
  "based_on_round": null,
  "questions": [ ... ]
}
```

- `grade`: integer 1-16 (13+ means college), or leave it out and set `reading_level` to one of the `level` words.
- `settings.timer_minutes`: a number fills in the timer box; the student still presses Start. `null` lets them choose.
- `based_on_round`: in round 2 and later, the round being followed up.
- Question ids: `r<round>-q<two digits>` (`r1-q07`, `r2-q03`). Ids must be unique within a quiz.

## 2. Fields every question has

| Field | Required | What it is |
|---|---|---|
| `id` | yes | `r1-q07` |
| `type` | yes | one of the 12 types below |
| `topic` | yes | the broad area, matching one of the session topics ("Cell membrane transport"). The validator mixes questions by topic. |
| `concept` | yes | the single idea tested, short and specific ("osmosis moves water, not solutes"). Round 2 is built from missed concepts, so name concepts the same way each time. |
| `prompt` | yes (not for `two_part`) | the question itself |
| `explanation` | yes | 1-3 plain sentences on why the right answer is right. Students see it on every question, right or wrong. |
| `source` | yes | `{"title": "OpenStax Biology 2e, 5.2 Passive Transport", "url": "https://openstax.org/..."}`. Use `"sources": [...]` for more than one. Facts from the student's own review sheet get `{"title": "Your review sheet", "type": "student_material"}`. After the fact-check, add `"quote"`: the short excerpt that backs the answer, which the student sees as "Source says: …". |
| `passage` | no | a short scenario written for this one question, shown above the prompt |
| `passage_ref` | no | id of a shared reading passage in the quiz's `passages` (real public-domain text; see `references/passages.md`) |
| `table` | no | a data table shown above the prompt (see "Math, tables and data") |
| `points` | no | default 1 |
| `difficulty` | no | `easy`, `medium`, `hard` |
| `angle` | no | how the question approaches the concept (see rewording.md); required in round 2+ |
| `based_on` | no | in round 2+, the id of the earlier question this one follows up |

## 3. The 12 question types

The **menu label** is what to show the student when they choose formats.

### mc: Multiple choice (one answer)
Menu label: "Multiple choice". Cover both directions as separate *angles*:
**term → definition** ("Which best describes *osmosis*?") and
**definition → term** ("What is the movement of water across a membrane called?").

```json
{"id":"r1-q01","type":"mc","topic":"Cell membrane transport","concept":"osmosis definition",
 "prompt":"What is osmosis?",
 "choices":["Water moving across a membrane from low solute to high solute",
            "Any molecule moving from high to low concentration",
            "The cell using energy to pump in sugar",
            "A cell taking in a large particle by wrapping around it"],
 "answer":0,
 "rationales":[null,
   "That is diffusion in general. Osmosis is only about water.",
   "That is active transport, which uses energy. Osmosis needs no energy.",
   "That is endocytosis."],
 "explanation":"Osmosis is the diffusion of water across a membrane. Water moves toward the side with more dissolved stuff.",
 "source":{"title":"OpenStax Biology 2e, 5.2 Passive Transport","url":"https://openstax.org/books/biology-2e/pages/5-2-passive-transport"}}
```
`answer` is a 0-based index. `rationales` (one per choice, `null` for the
right one) is what the page shows a student who picked that choice, so give
every wrong choice a real reason. The page doesn't shuffle choices, so spread
right answers across A-D yourself.

### multi_select: Select all that apply
Menu label: "Select all that apply". State tests call this multiple-select. All-or-nothing scoring, as on most state tests.
```json
{"type":"multi_select","prompt":"Which of these are found in plant cells but NOT animal cells?",
 "choices":["Cell wall","Mitochondria","Chloroplast","Ribosome","Large central vacuole"],
 "answer":[0,2,4],"select_count":null,"rationales":[null,"Animal cells have mitochondria too.",null,"All cells have ribosomes.",null], "...":"..."}
```
Set `select_count` (e.g. 2) to print "Select 2." instead of "Select all that apply."

### true_false: True or false
Menu label: "True or false". Add `correction`, which rewrites a false statement so it's true. The page shows it to a student who got it wrong.
```json
{"type":"true_false","prompt":"Prokaryotic cells have a nucleus.","answer":false,
 "correction":"Prokaryotic cells do not have a nucleus; their DNA floats in the cytoplasm.", "...":"..."}
```
Write the statement so it is plainly true or false. Avoid "always" and "never" traps unless the point is that an exception exists.

### fill_blank: Fill in the blank
Menu label: "Fill in the blank". Each `___` (3+ underscores) becomes a text box. `answers` holds one list of accepted answers per blank.
```json
{"type":"fill_blank","prompt":"The ___ controls what enters and leaves the cell.",
 "answers":[["cell membrane","plasma membrane","membrane"]], "strict":false, "...":"..."}
```
List the common correct variants (spellings, singular or plural, synonyms). Answers that match grade instantly. Any that don't match go to you (Claude) to judge for spelling slips or acceptable synonyms. Set `"strict": true` when the exact word *is* the skill, such as a spelling or vocabulary quiz; then a miss is simply wrong. Use one or two blanks and put each where only one idea fits.

### inline_choice: Choose the word (drop-down)
Menu label: "Choose the word (drop-down)". This is the drop-down cloze format of state online tests.
```json
{"type":"inline_choice","prompt":"Water moves {{0}} the cell when the outside solution is {{1}}.",
 "blanks":[{"options":["into","out of"],"answer":1},{"options":["hypertonic","hypotonic","isotonic"],"answer":0}], "...":"..."}
```

### matching: Matching
Menu label: "Matching". `answer[i]` is the index in `right` that matches `left[i]`. Give 1-2 extra `right` items so the last match isn't free, and shuffle `right` so it doesn't line up with `left`.
```json
{"type":"matching","prompt":"Match each organelle to its job.",
 "left":["Mitochondria","Ribosome","Golgi apparatus"],
 "right":["Packages and ships proteins","Makes proteins","Releases energy from food","Stores water"],
 "answer":[2,1,0], "...":"..."}
```
Partial credit: each correct pair earns its share of the point.

### ordering: Put in order
Menu label: "Put in order (sequence)". List `items` in the **correct** order; the page shuffles them. Good for timelines, process steps, life cycles and steps of a math method. Partial credit by position.
```json
{"type":"ordering","prompt":"Put the stages of mitosis in order.","items":["Prophase","Metaphase","Anaphase","Telophase"], "...":"..."}
```

### classify: Sort into groups
Menu label: "Sort into groups". This is the drag-and-drop or table-match format of state tests.
```json
{"type":"classify","prompt":"Sort each example into the right type of transport.",
 "categories":["Passive transport","Active transport"],
 "items":[{"text":"Oxygen diffusing into a cell","category":0},{"text":"Sodium-potassium pump","category":1},{"text":"Water moving by osmosis","category":0}], "...":"..."}
```

### numeric: Number answer
Menu label: "Number answer (math and science)". This is the typed-number (keypad) format of state tests. Use `tolerance` for rounding; the page accepts `3/4` and `1,200`.
```json
{"type":"numeric","prompt":"A car goes 150 miles in 3 hours. What is its average speed?","answer":50,"unit":"mph","tolerance":0, "...":"..."}
```

### short_answer: Short answer
Menu label: "Short answer (you grade it)". You (Claude) always grade these.
```json
{"type":"short_answer","prompt":"Explain why a cell placed in salt water shrinks.",
 "model_answer":"Salt water has more solute than the cell, so water moves out of the cell by osmosis and the cell shrinks.",
 "key_points":["water moves out of the cell","by osmosis / diffusion of water","because the outside has more solute (hypertonic)"], "...":"..."}
```
2-4 `key_points`. Score = share of key points the answer gets across, in the student's own words. A full answer with a spelling slip still earns full credit.

### two_part: Two-part (Part A / Part B)
Menu label: "Two-part (answer + evidence or reasoning)". This is the "evidence-based selected response" of state ELA, science and social studies tests. Part A asks for a claim or answer; Part B asks for the evidence or reasoning that supports *that* answer. Both parts must be right to earn the point.
```json
{"type":"two_part","topic":"Reading: central idea","concept":"identify central idea with evidence",
 "passage":"(short passage, quoted from a public-domain or openly licensed text)",
 "part_a":{"prompt":"What is the central idea of the passage?","choices":["...","...","...","..."],"answer":2,"rationales":[...]},
 "part_b":{"prompt":"Which sentence from the passage best supports your answer to Part A?","choices":["...","...","...","..."],"answer":1},
 "explanation":"...", "source":{...}}
```
`part_b.answer` may be a list for "choose two sentences".

### label_diagram: Label the diagram
Menu label: "Label a diagram". The student picks a label for each numbered spot on a picture. State science tests use this often (cell parts, the water cycle, a circuit, a map). Partial credit per spot.
```json
{"type":"label_diagram","topic":"Cell structure","concept":"locate organelles",
 "prompt":"Label the parts of this animal cell.",
 "image":{"src":"media/animal-cell.png","alt":"an animal cell with a round nucleus near the center and several oval organelles",
          "credit":"Wikimedia Commons, LadyofHats, public domain","url":"https://commons.wikimedia.org/wiki/File:..."},
 "markers":[{"x":48,"y":45},{"x":22,"y":30},{"x":91,"y":55,"hint":"the outer edge"}],
 "labels":["Nucleus","Mitochondrion","Cell membrane","Ribosome"],
 "answer":[0,1,2], "explanation":"...", "source":{...}}
```
- **The image.** Use only openly licensed or public-domain pictures: OpenStax figures (CC BY 4.0), Wikimedia Commons files marked public domain or CC BY / CC BY-SA, NASA, NOAA, USGS, NPS, CDC, NIH. Download it into the session's `media/` folder (`curl -L -o <session>/media/<name>.png <direct file URL>`). Put the creator and license in `credit` and the file's page in `url`. Pick a picture **without printed labels** near the spots (or one where they're unreadable), or the answer is given away.
- **The spots.** `x` and `y` are percent of the image's width and height from the top-left corner. Add 1-2 more labels than spots, as distractors. `hint` is optional, for spots that are hard to see.
- **Check the spots.** Run `python3 SKILL_DIR/scripts/diagram_preview.py <quiz.draft.json> <question id>` and look at the PNG it writes. Each number should sit on the part named beside it. Move the x/y and rerun until every spot is right. Guessed coordinates are often off, so do this every time.
- `alt` describes the picture without naming the answers; read-aloud uses it.

## Math, tables and data

- **Math** uses LaTeX between `\(` and `\)` inline, or `$$ ... $$` on its own line, in any prompt, choice, passage, explanation or model answer. In JSON, backslashes double: `"What is \\(\\frac{3}{4} \\times 2^{3}\\)?"`. The page renders it with KaTeX (bundled, works offline), and read-aloud says it in words ("3 over 4 times 2 cubed"). Don't use single `$` (it's left alone so prices like $5 stay plain).
- **Not inside drop-downs:** `matching.right`, `classify.categories` and `inline_choice` options appear in drop-down menus, which can't show formatted math. Write them in plain text (`x^2`, `3/4`), or use mc instead. The validator warns.
- **Data tables** for graph and data questions: add `"table": {"caption": "Plant height", "headers": ["Week", "Height (cm)"], "rows": [["1","4"],["3","12"]]}` to any question. It shows above the prompt, prints, and is read aloud. Good for `data` angle questions in science, math and social studies.

## 4. Writing in plain language

Students should struggle with the *idea*, never with the *wording*.

- One question asks one thing. If you need "and", it's probably two questions.
- Short sentences, everyday words, active voice. Use the course's key terms, because that vocabulary is what's being tested, but don't add other hard words.
- Aim at or below the student's grade for reading level. The validator flags questions that read 3+ grades too high.
- Put the question at the end of the prompt and the setup first: "A plant is kept in a dark closet for a week. What will most likely happen to it?"
- Bold or capitalize negatives when you must use them (NOT, EXCEPT), and use them rarely.
- No trick wording, double negatives, or "which is the *most* correct" with two defensible answers.
- Same style as the course: if the review sheet says "plasma membrane", use that term.
- Numbers and units written the way the student's textbook writes them.

Before and after:
- Too hard to read: "Which of the following organelles is principally responsible for the synthesis of adenosine triphosphate via cellular respiration?"
- Plain: "Which organelle makes most of the cell's ATP (energy)?"

## 5. Distractors (wrong choices) that teach

A wrong choice is useful when a student who holds a common misconception
would pick it. Then the rationale explains exactly the mistake.
- Build each distractor from a real mistake: a related term (diffusion vs. osmosis), a reversed relationship, a common calculation error, the right fact from the wrong era or place.
- Keep choices parallel: similar length, same grammar, same kind of thing. Don't make the right answer the longest or most detailed.
- Avoid "all of the above" and "none of the above" (the validator warns about them).
- 4 choices for grades 3+, 3 choices for K-2.

## 6. Which formats fit which level and subject

| | Good defaults |
|---|---|
| K-2 | mc (3 choices), true_false, matching with short words, ordering (story events) |
| 3-5 | mc, true_false, fill_blank, matching, numeric, classify |
| 6-8 | mc, multi_select, fill_blank, inline_choice, numeric, classify, two_part, short_answer |
| 9-12 / AP | all; add two_part and short_answer for ELA, history and science; numeric for math, chemistry and physics |
| College | mc, multi_select, short_answer, numeric, two_part |
| Certs / licenses / civics | mc (matches the real exam), true_false, multi_select |

| Subject | Formats that shine |
|---|---|
| Vocabulary, languages | mc both directions, fill_blank (strict for spelling), matching |
| Math | numeric, mc with error-based distractors, ordering (solution steps) |
| Science | mc, classify, inline_choice, numeric, short_answer (explain a result) |
| History, civics | ordering (timelines), matching (people ↔ actions), two_part with a primary source passage, short_answer (cause/effect) |
| ELA reading | two_part, mc on a passage, short_answer |
