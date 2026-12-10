# test-prep: a Claude skill for practice tests and quizzes

Tell Claude what's on your test. It builds a practice quiz from trusted,
cited sources, opens it in your browser, grades it, explains everything you
missed, and then writes a new round that asks about your weak spots in
different ways.

Made for the US school system: K-12 (by state and grade), AP, college
courses, and certification or license exams.

<p align="center"><img src="docs/images/demo.gif" alt="Taking a quiz, seeing the graded results with explanations, reviewing with flashcards, and the teacher tools" width="720"></p>

## What it does

1. **Asks what you're studying.** Topics (typed, or a photo of your review sheet), course, grade, state, the question formats you want, and how many questions (10, 20, 40, 50, 100, or any number up to 200). If you've practiced this course before, it offers to start with the ideas that are due for review.
2. **Researches from trusted sources** such as your state's standards, OpenStax, NASA, NIH, the National Archives and the Library of Congress. Every question links to its source.
3. **Fact-checks every question** with a separate check against the cited page before you see it. The page shows the exact sentence from the source that backs the answer.
4. **Writes questions in plain, clear language** in the formats real US tests use: multiple choice (term → definition and definition → term), select all that apply, true or false, fill in the blank, drop-down "choose the word", matching, put in order, sort into groups, number answers, short answer, two-part (Part A / Part B evidence), and label-the-diagram. It also handles math (fractions, exponents, equations), data tables, and real public-domain reading passages.
5. **Mixes topics in random order**, so you have to switch between ideas the way a real test makes you.
6. **Opens an interactive quiz** in your browser with an optional timer. Mark how sure you are on each question. Your answers save as you go.
7. **Grades you** with a percent and letter grade. For every miss it shows the right answer, why your answer was wrong, an explanation and the source. Claude grades the written answers fairly, so a small spelling slip doesn't cost you. Right answers you marked as guesses count as still to learn.
8. **Makes the next round** when you press a button: the ideas you missed, asked from new angles and often in new formats, plus a few you got right. It charts your progress across rounds.
9. **Tracks readiness over time.** A "Ready for the test?" meter per topic, and spaced review that brings ideas back just before you'd forget them.

<p align="center"><img src="docs/images/explanation.png" alt="A graded question showing your answer, the correct answer, an explanation and the source link" width="620"></p>

## Buttons on the quiz page

| For students | For parents | For teachers |
|---|---|---|
| **Flashcards** of everything you missed or guessed | **Parent summary**: a one-page report with strong areas, what to practice and how to help at home | **Teacher tools**: printed A and B versions with separate keys |
| **Study sheet** to print, grouped by topic | **Print results** | **Google Forms**: a script that builds a self-grading quiz form |
| **Review what's due** for a short spaced-review quiz | | **Print test** with or without an answer key |
| **Aa** settings: bigger text, an easy-to-read font, extra spacing, high contrast, read-aloud, extended time (1.5× or 2×) | | |
| **Export CSV** | | |

<p align="center">
<img src="docs/images/flashcards.png" alt="Flashcard of a missed question" width="420">
<img src="docs/images/teacher-tools.png" alt="Teacher tools panel with A/B versions and Google Forms" width="300">
</p>

## Two versions

| | **test-prep** | **test-prep-easy** |
|---|---|---|
| Where | Claude Code (terminal, desktop Code tab, IDE) | Claude.ai and the Claude apps |
| Install | a plugin, plus Python on your computer | nothing |
| The quiz | opens in your browser from a small local helper | arrives as one interactive page in the chat |
| Written answers | graded by Claude | you compare yours with a model answer |
| Next round | one button | copy a note from the page into the chat |

Both write the same fact-checked questions and have the same page: every
question type, flashcards, study sheet, parent summary, teacher tools,
readiness meter and accessibility settings. Install one or the other, not
both. The easy version lives in [`plugins/test-prep-easy`](plugins/test-prep-easy).

## Install

You need [Claude Code](https://claude.com/claude-code) (including the Code tab of the Claude desktop app), Python 3.9+, and a web browser.

**As a Claude Code plugin (recommended):**

```text
/plugin marketplace add geonex88/test-prep
/plugin install test-prep@test-prep
```

**Or copy the skill folder:**

```bash
git clone https://github.com/geonex88/test-prep.git
mkdir -p ~/.claude/skills
cp -R test-prep/skills/test-prep ~/.claude/skills/
```

**Claude.ai and the Claude apps:** use the no-install version. Zip `plugins/test-prep-easy/skills/test-prep-easy` and upload it under Settings → Capabilities → Skills, with "Create and edit files" turned on.

## Use it

Just ask, for example:

- "Help me study for my 8th grade US History test on the Constitution. I'm in Virginia."
- "Make me a 20-question quiz on cell organelles and membrane transport for 9th grade biology in Texas." (and attach a photo of the review sheet)
- "I have an AP Chem unit test on stoichiometry Friday. Can you build me a practice test?"
- "I'm a 4th grade teacher in Florida. Make a printable 15-question fractions quiz with an answer key."
- "Quiz me for my CompTIA A+ Core 1 exam on networking."

Sessions are saved under `~/test-prep/`, one folder per test, with every
round's questions, answers and grades.

## How it works

```
skills/test-prep/
├── SKILL.md                      # the workflow Claude follows
├── references/
│   ├── question-formats.md       # every question type, its JSON, writing tips, math and tables
│   ├── sources.md                # trusted US sources by subject, fallbacks, what to avoid
│   ├── passages.md               # public-domain reading passages for ELA and history
│   ├── fact-check.md             # the independent fact-check
│   └── rewording.md              # how follow-up rounds ask the same idea new ways
├── scripts/
│   ├── server.py                 # local-only helper (127.0.0.1) that serves the quiz
│   ├── status.py                 # tells Claude when to grade or write the next round
│   ├── validate_quiz.py          # checks each quiz and mixes the topic order
│   ├── progress.py               # readiness per topic and spaced-review schedule
│   ├── diagram_preview.py        # draws diagram spots so Claude can check them
│   ├── build_artifact.py         # packs a session into one self-contained quiz page
│   └── import_note.py            # reads the note a student pastes back from that page
└── assets/
    ├── quiz.html                 # the quiz page
    ├── engine.js                 # grading, scoring and mastery (shared, tested)
    ├── exports.js                # A/B versions and Google Forms
    ├── katex/, fonts/            # bundled math rendering and readable font, so it works offline
    └── example/                  # a sample session

plugins/test-prep-easy/           # the no-install version (same files, a different SKILL.md)
```

Try the sample without Claude:

```bash
cp -R skills/test-prep/assets/example /tmp/tp-demo
python3 skills/test-prep/scripts/server.py --session /tmp/tp-demo --background --open
```

Run the tests:

```bash
python3 -m unittest discover -s tests
node --test tests/*.test.mjs
```

## Privacy

Everything stays on your computer. The helper listens only on `127.0.0.1`
and uses only Python's standard library. The quiz page loads nothing from the
internet (math and fonts are bundled) except the source links you click.
Exports are built in your browser and saved where you choose.

## Accuracy

Questions are written by an AI from cited sources and fact-checked against
them, but mistakes are still possible. Each question links to its source, so
check anything that looks off and follow your teacher's materials when they
differ. Practice scores are a guide, not a prediction of your real score.

## Credits

- [KaTeX](https://katex.org) (MIT) for math.
- [Atkinson Hyperlegible](https://www.brailleinstitute.org/freefont/) by the Braille Institute (SIL Open Font License) for the easy-to-read font.

## License

MIT. See [LICENSE](LICENSE).
