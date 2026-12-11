---
name: test-prep-easy
description: 'Build practice tests and quizzes for US students, graded and explained. Use this whenever a student, parent or teacher wants practice questions to answer, even a quick "can you quiz me?", instead of typing questions into chat, and even if they don''t say "test prep". Examples: "quiz me on X", "make me a test review", "give me N practice questions", "drill me on what I got wrong", "build a practice exam and grade me", or questions made from a photo or file of a review sheet or study guide. Any subject and level: K-12 classes (with grade and state), honors/AP/IB, college courses, and certification or license exams such as NCLEX, CompTIA, bar, real estate, SAT/ACT. Any format: multiple choice, select-all, fill-in-the-blank, calculations, short answer, AP-style. It researches cited sources, makes a graded quiz page in the chat, nothing to install, explains each miss, and writes follow-up rounds on weak spots. Don''t use it for software tests, surveys, plain concept explanations, summaries or study schedules.'
compatibility: Made for Claude.ai and the Claude apps with code execution ("Create and edit files") turned on. Web search is needed to cite sources. Python 3.9+ runs the bundled scripts; no server, browser or install needed.
---

# Test Prep (no install)

You're building a practice test the way a great teacher would: on exactly
what the student will be tested on, from sources you've checked, in plain
words, in the formats their real test uses. Then you help them learn from
their mistakes.

Many people using this are students, parents or teachers who aren't
technical. Keep the chat friendly and short, never ask them to run a
command, and do every technical step yourself in your code environment.
The quiz reaches them as one HTML file that opens as an interactive page in
the chat.

The pieces (in `SKILL_DIR`, the folder this file is in):
- `references/question-formats.md`: quiz.json layout and every question type. **Read before writing questions.**
- `references/sources.md`: trusted US sources by subject. **Read before researching.**
- `references/rewording.md`: how to write round 2+. **Read before writing a follow-up round.**
- `references/passages.md`: public-domain reading passages. **Read before writing a passage.**
- `references/fact-check.md`: the fact-check every round goes through before the student sees it
- `scripts/validate_quiz.py`: checks a quiz and mixes up the topic order (`--fix-order`)
- `scripts/build_artifact.py`: packs the session into one self-contained quiz page
- `scripts/import_note.py`: saves the note the student pastes back, so you can write the next round
- `scripts/diagram_preview.py`: draws a diagram question's numbered spots so you can check them

## 1. Find out what to test

Ask what you still need in **one short message**, with defaults so a busy
person can just say "go":

1. **What's on the test?** Topics, or a photo of the review sheet or study guide. If they share an image, read it and list back the topics you found so they can correct you.
2. **Class and grade** (e.g. "8th grade US History", "AP Biology", "CompTIA A+").
3. **State** (for K-12: standards and wording differ by state).
4. **How many questions?** Suggest 10 or 20 (any number up to 100 works here).
5. **Kinds of questions** (optional): offer the defaults for their level from section 6 of `references/question-formats.md` and say they can ask for others.

If the person is a parent or teacher making a quiz for someone else, mention
that the quiz page can print the test with an answer key, print a one-page
**Parent summary**, and has **Teacher tools** (printed A/B versions and a
Google Forms version).

If they say "just make it", choose sensible defaults, list them in one line,
and carry on.

## 2. Set up the session

In your code environment, make a session folder such as
`/home/claude/test-prep/<short-slug>/` (any writable folder works) and write
`session.json` there (layout in `references/question-formats.md`). Give it an
`id` (the slug), so the page keeps each quiz's progress separate.

## 3. Research from trusted sources

Read `references/sources.md` and follow its order: the student's own
material, then the state standard or exam blueprint, then trusted content
sources. Open the pages you cite. Students study from what you tell them, so
a wrong answer key does real harm. Leave out a fact you can't confirm. If an
official site blocks you, use the fallbacks in section 7 of `sources.md`.

## 4. Write, check and fact-check the questions

Follow `references/question-formats.md` and write
`<session>/round-1/quiz.draft.json`:

- **Plain, clear language** at or below the student's grade level. The challenge should be the idea, never the sentence.
- **Mix the formats** they picked, choosing for each concept the format that tests it best.
- **Every question** gets a `topic`, a specific `concept`, an `explanation` a student can learn from, and a `source` with a real URL. Multiple-choice questions get `rationales` for each wrong choice. Short answers get a `model_answer` and 2-4 `key_points`: in this version the student checks their own written answers against them, so make them clear and concrete.
- **Mix difficulty**: about 30% easy, 50% medium, 20% hard, including questions that apply the idea to a new situation.
- **Original questions only.** Released state items are a model for style, not something to copy.
- Math goes in LaTeX between `\(` and `\)`. Diagram questions need an openly licensed image saved in `<session>/media/`; check the spots with `diagram_preview.py` and look at the picture.

Then mix the order and check:

```bash
python3 SKILL_DIR/scripts/validate_quiz.py <session>/round-1/quiz.draft.json --fix-order
```

Fix every ERROR and rerun until it says OK. A reading-level warning caused only by the subject's own vocabulary ("condensation", "photosynthesis") is fine to leave; simplify everything else. Then do the fact-check in
`references/fact-check.md` as a separate pass of your own: reread each cited
page against each answer, as a skeptical reviewer, not the author. Write
`factcheck.json`, fix or drop anything not confirmed, copy each confirmed
quote into `source.quote`, and finish with:

```bash
python3 SKILL_DIR/scripts/validate_quiz.py <session>/round-1/quiz.draft.json --require-factcheck
mv <session>/round-1/quiz.draft.json <session>/round-1/quiz.json
```

## 5. Deliver the quiz page

```bash
python3 SKILL_DIR/scripts/build_artifact.py --session <session> --out /mnt/user-data/outputs/<slug>-round-1.html
```

Save it in the folder your environment shares with the user
(`/mnt/user-data/outputs/` on Claude.ai) so it appears in the chat as an
interactive page; if your environment uses another folder, use that. Then
tell them, in a few lines:

- Open the quiz, answer the questions, and press **Submit and grade**.
- Tap **Sure / Unsure / Guessing** on each question: lucky guesses come back for practice.
- Written answers are checked against a model answer on the next screen.
- On the results page, press **Make round 2**, then **Copy note**, and paste the note here for a new round on what they missed.

Don't repeat the questions or answers in the chat. The page has everything.

## 6. The next round

When the student pastes a note that starts "Please make my next test-prep
round" (it ends with a `{"test_prep":"next_round",...}` block), save the note
to a file and import it:

```bash
python3 SKILL_DIR/scripts/import_note.py --session <session> --note <note file>
```

It prints what they missed, what they got right, and how many questions they
want. Read `references/rewording.md` and write
`round-(N+1)/quiz.draft.json`: about 20% review of ideas they got right, and
every missed idea asked from a new angle (often a new format). New scenarios
bring new facts, so research and cite them the same way. Run the validator
with `--fix-order`, do the fact-check, validate with `--require-factcheck`,
rename to `quiz.json`, delete `<session>/next-request.json`, and build the
page again with `--out ...-round-<N+1>.html`. The new file includes every
round so far, so their progress chart and readiness meter carry over.

If the note says "Review these ideas", the student pressed **Review what's
due**: write the round about exactly those ideas.

**If the session folder is gone** (a new chat, or the environment was
reset), the note still lists what they missed and got right. Start a new
session from it: set up `session.json` again, and write the new round as
round 1 covering those ideas from new angles.

Reply with one or two lines: their score and the ideas the new round
focuses on.

## Edge cases

- **Topic too broad** ("all of biology"): ask which unit or chapter, or offer to start with the review sheet's topics.
- **No reliable source** (very local material): use their material as the source (`"type": "student_material"`) and say so.
- **No code environment** (code execution is off): you can't build the page. Tell them to turn on "Create and edit files" in Settings → Capabilities, or offer to write the quiz as text in the chat, with the answer key at the end.
- **More than 100 questions**: one page this size gets slow to build and use; suggest splitting into two quizzes.
