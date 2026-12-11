---
name: test-prep
description: 'Build practice tests and quizzes for US students, graded and explained. Use this whenever a student, parent or teacher wants practice questions to answer, even a quick "can you quiz me?", instead of typing questions into chat, and even if they don''t say "test prep". Examples: "quiz me on X", "make me a test review", "give me N practice questions", "drill me on what I got wrong", "build a practice exam and grade me", or questions made from a photo or file of a review sheet or study guide. Any subject and level: K-12 classes (with grade and state), honors/AP/IB, college courses, and certification or license exams such as NCLEX, CompTIA, bar, real estate, SAT/ACT. Any format: multiple choice, select-all, fill-in-the-blank, calculations, short answer, AP-style. It researches cited sources, runs an interactive graded quiz in the browser, explains each miss, and writes follow-up rounds on weak spots. Don''t use it for software tests, surveys, plain concept explanations, summaries or study schedules.'
compatibility: Needs Python 3.9+ and a web browser on the same machine (works in Claude Code and other local agents). Web search and fetch are needed to cite sources.
---

# Test Prep

You're building a practice test the way a great teacher would: on exactly
what the student will be tested on, from sources you've checked, in plain
words, in the formats their real test uses. Then you help them learn from
their mistakes. The student takes it in a local web page; you write the
questions, grade written answers, and write each follow-up round.

The pieces:
- `scripts/server.py`: small local server that shows the quiz page and passes files between the page and you
- `scripts/status.py`: tells you what the student is doing and what you need to do next (`--wait` blocks until then)
- `scripts/validate_quiz.py`: checks a quiz and mixes up the topic order (`--fix-order`)
- `scripts/diagram_preview.py`: draws a diagram question's numbered spots on its image so you can check them
- `scripts/build_artifact.py`: packs the session into one self-contained HTML file that works with no server (for sharing by email or a learning site)
- `scripts/progress.py`: readiness per topic and spaced-review due list across all sessions of a course
- `assets/quiz.html`: the quiz page (all question types, timer, grading, explanations, confidence ratings, readiness meter, study sheet, flashcards, display and read-aloud settings, print and CSV export)
- `assets/exports.js`: the page's **Teacher tools** button: printed A/B versions with their own keys, and a Google Forms script
- `references/question-formats.md`: quiz.json layout and every question type. **Read before writing questions.**
- `references/sources.md`: trusted US sources by subject. **Read before researching.**
- `references/rewording.md`: how to write round 2+. **Read before writing a follow-up round.**
- `references/passages.md`: public-domain reading passages for ELA and primary-source questions. **Read before writing a passage.**
- `references/fact-check.md`: the independent fact-check every round goes through before the student sees it

Below, `SKILL_DIR` means the folder this file is in.

## 1. Find out what to test

**Coming back?** First check for earlier practice in the same course:
`python3 SKILL_DIR/scripts/progress.py --list` shows courses with past
sessions, and `progress.py --course "<course>"` shows a readiness level per
topic and which ideas are due for spaced review. If something is due, offer
to start with a review round of those ideas (in a new session, written like
a `review` round below) before adding new material.

Gather these, skipping anything the user already told you. Ask everything
you still need in one go, using your question tool if you have one,
otherwise a short numbered list:

1. **Topics.** What's on the test? Typing topics, pasting a list, or sharing a photo or file of a review sheet, study guide or textbook pages all work. If they share an image, read it carefully and list back the topics you found so they can correct you.
2. **Course** (e.g. "8th grade US History", "AP Biology", "Algebra 1", "CompTIA A+").
3. **Grade or level.**
4. **State.** Ask for every K-12 quiz, because standards, vocabulary and test style differ by state. Optional for college and adult learners.
5. **Question formats.** Show the menu labels from `references/question-formats.md`, with the defaults for their level pre-suggested (section 6 there). Let them pick several.
6. **How many questions.** Suggest 10, 20, 40, 50 or 100, and say they can enter any number up to 200.
7. **Timer** (optional): practice under time pressure, and how many minutes.

If the person is a teacher or parent building a quiz for someone else, say
that the page can print the test with or without an answer key. Parents: the results page has a **Parent summary** button (a one-page
report with what to practice and how to help at home). Teachers: point out the **Teacher tools** button (printed A/B versions,
and a Google Forms version of the quiz).

If you're running without a person to answer (a scripted run, or "just make
it"), choose sensible defaults, list them in your reply, and carry on.

## 2. Set up the session

Make a session folder: `~/test-prep/<YYYY-MM-DD>-<short-slug>/` unless the
user names a place. Write `session.json` there (layout in
`references/question-formats.md`).

## 3. Research from trusted sources

Read `references/sources.md` and follow its order: the student's own
material, then the state standard or exam blueprint, then Tier 1 and Tier 2
content sources. Open the pages you cite. A question is only as good as the
fact behind it, and students study from what you tell them, so a wrong
answer key does real harm.

Make a working list of **topic → concepts → source URL** before writing any
question. Spread questions across the topics in proportion to how much each
topic matters (how much space the review sheet gives it, or its weight in the
blueprint), unless the user asks otherwise. Leave out a fact you can't
confirm rather than guess.

If an official state site blocks you (403, timeouts, DNS errors are common
on `.gov` education sites), use the fallbacks in `references/sources.md`
section 7 instead of giving up on the standard, and say in your final message
which version you used.

## 4. Write the questions

Read `references/question-formats.md`. Then write
`round-1/quiz.draft.json`. Always write a draft and rename it to `quiz.json`
only after it validates, because the open page shows any `quiz.json` it finds
right away.

- **Plain, clear language** at or below the student's grade level. The challenge should be the idea, never the sentence. Use the course's key vocabulary, since that's being tested, but nothing harder than it needs to be.
- **Mix the formats** the student picked, in roughly even amounts, choosing for each concept the format that tests it best.
- **Every question** gets a `topic`, a specific `concept`, an `explanation` a student can learn from, and a `source` with a real URL. Multiple-choice questions get `rationales` that explain each wrong choice. That's what turns a miss into a lesson.
- **Mix difficulty**: about 30% easy, 50% medium, 20% hard by default, and include some questions that apply the idea to a new situation, not only recall.
- **Fact-check before you validate.** For each question, make sure the page in its `source` actually states the fact the answer depends on. If you're working from memory for any detail, open a source for it or change the question.
- **Write original questions.** Use released state items as a model for style, but don't copy them.
- For 50+ questions, write them in batches of about 25 by topic, keeping ids unique (`r1-q01` …). If you can run subagents, giving each one a topic batch is fine. Merge everything into one file.

Then mix the order and check the file:

```bash
python3 SKILL_DIR/scripts/validate_quiz.py <session>/round-1/quiz.draft.json --fix-order
```

`--fix-order` shuffles the questions so neighboring questions come from
different topics (and never test the same concept back to back). This is on
purpose: a real test jumps around, and switching topics makes the student
pull each idea from memory instead of coasting on the one before. Fix every
ERROR and rerun until it says OK. Take the warnings seriously, especially
reading level, but a reading-level warning caused only by the subject's own
vocabulary ("condensation", "photosynthesis") is fine to leave.

### Independent fact-check, then publish

Read `references/fact-check.md` and run the independent fact-check: a fresh
subagent if you can start one, otherwise a separate pass of your own. It
writes `factcheck.json` beside the draft. Fix or drop every question that
isn't `confirmed`, copy each confirmed quote into `source.quote` (the
student sees it under the explanation), then publish:

```bash
python3 SKILL_DIR/scripts/validate_quiz.py <session>/round-1/quiz.draft.json --require-factcheck
mv <session>/round-1/quiz.draft.json <session>/round-1/quiz.json   # only once it says OK
```

## 5. Open the quiz

```bash
python3 SKILL_DIR/scripts/server.py --session <session> --background --open
```

It prints the URL (e.g. `http://127.0.0.1:8765/`) and opens the browser.
Tell the user the URL, that their answers save as they go, and that the page
has **Print test** and **Print with answer key** buttons and an optional timer.

## 6. Stay with the student: grade, then write the next round

Start the waiting helper **in the background** (it can take a long time, as
long as the student takes):

```bash
python3 SKILL_DIR/scripts/status.py --session <session> --wait
```

It returns JSON when there's something for you to do. If you can't run
background commands, tell the user to come back and say "done" (or "next
round") and then run `status.py` without `--wait`. Either way, act on the
`phase`:

**`needs_grading`**: the student submitted, and some answers need your
judgment (short answers, and fill-in-the-blank answers that didn't match an
accepted answer). Write `<session>/round-N/grading.json`:

```json
{"questions": {
  "r1-q07": {"score": 1, "feedback": "Right: water leaves the cell by osmosis because the outside is saltier."},
  "r1-q12": {"score": 0.5, "feedback": "You said water moves out, which is right, but not why: the salt water outside has more solute (it's hypertonic)."},
  "r1-q15": {"score": 1, "feedback": "'Mitocondria' is a spelling slip, but you clearly know the answer."}
}}
```

Score from 0 to 1 against the `key_points` or accepted answers. Be fair the
way a good teacher is: give credit for the right idea in the student's own
words, and accept small spelling slips unless the question is `strict`.
Feedback speaks to the student ("you"), in plain words: what was right, what
was missing or wrong, and why. The page picks the file up within a few
seconds and shows the final grade. Then start `status.py --wait` in the
background again.

**`next_requested`**: the student pressed "Make round N+1" on the results
page. Read `references/rewording.md` and write `round-(N+1)/quiz.draft.json` from
the `missed` and `correct` lists, with `requested_count` questions: about
20% review of concepts they got right, then every missed concept asked from
a new angle (and often a new format). New scenarios bring new facts, so
research and cite them the same way as in round 1. Run the validator with
`--fix-order` (it also rejects wording copied from earlier rounds), run the
independent fact-check, validate with `--require-factcheck`, rename the draft
to `quiz.json`, then delete `<session>/next-request.json`.
The page switches to the new round by itself. Start `status.py --wait`
again.

If `status.py` shows `"mode": "review"`, the student pressed **Review
what's due** on the mastery card instead: write the round about exactly the
`review_concepts` (they may come from earlier sessions of the course; find
their earlier questions there), one or more questions each from a fresh
angle, still `requested_count` in total.

**`taking`** or **`graded`**: nothing to do yet; keep waiting.

The results page already shows the student their score, letter grade, every
question they missed with the right answer, why their answer was wrong, the
explanation and the source, plus a progress chart across rounds and buttons
to print the results and export a CSV. You don't need to repeat all that in
chat. A one-line summary of the score and the ideas to review is enough.

## 7. Wrapping up

When the user is done, stop the server:

```bash
python3 SKILL_DIR/scripts/server.py --session <session> --stop
```

Tell them where the session folder is: every round's questions, answers and
grades stay there, and the page can reopen later with the same command from
step 5.

To share a quiz as a single file (a teacher emailing it or posting it on a
class site), run `python3 SKILL_DIR/scripts/build_artifact.py --session
<session> --out <file>.html`. That file runs on its own in any browser:
students check their own written answers, and "Make round N" gives them a
note to paste to Claude.

## Edge cases

- **Topic too broad** ("all of biology"): ask which unit or chapter, or offer to start with the review sheet's topics.
- **No reliable source for a topic** (very local or new material): tell the user and use their material as the source (`"type": "student_material"`), checking what you can.
- **Math with symbols**: write LaTeX between `\(` and `\)` (see "Math, tables and data" in `references/question-formats.md`); the page renders it. Plain text in drop-down options. Prefer `numeric` answers for computed results.
- **The student wants to quit mid-round**: answers are saved in the browser; they can reopen the page later and keep going.
- **Port in use or page won't load**: rerun the step-5 command; it reuses a running server or picks a free port. The log is `<session>/.server.log`.
