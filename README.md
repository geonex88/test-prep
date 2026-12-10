# test-prep: a Claude skill for practice tests and quizzes

Tell Claude what's on your test. It builds a practice quiz from trusted,
cited sources, opens it in your browser, grades it, explains everything you
missed, and then writes a new round that asks about your weak spots in
different ways.

Made for the US school system: K-12 (by state and grade), AP, college
courses, and certification or license exams.

## What it does

1. **Asks what you're studying.** Topics (typed, or a photo of your review sheet), course, grade, state, the question formats you want, and how many questions (10, 20, 40, 50, 100, or any number up to 200).
2. **Researches from trusted sources** such as your state's standards, OpenStax, NASA, NIH, the National Archives and the Library of Congress. Every question links to its source.
3. **Writes questions in plain, clear language** in the formats real US tests use:
   multiple choice (term → definition and definition → term), select all that apply, true or false, fill in the blank, drop-down "choose the word", matching, put in order, sort into groups, number answers, short answer, and two-part (Part A / Part B evidence) questions.
4. **Mixes topics in random order**, so you have to switch between ideas the way a real test makes you.
5. **Opens an interactive quiz** in your browser with an optional timer. Your answers save as you go.
6. **Grades you** with a percent and letter grade. For every miss it shows the right answer, why your answer was wrong, an explanation and the source. Claude grades the written answers fairly, so a small spelling slip doesn't cost you.
7. **Makes the next round** when you press a button: the ideas you missed, asked from new angles and often in new formats, plus a few you got right. It grades that round too and charts your progress.
8. **Prints and exports.** Print the test (with or without an answer key, handy for teachers and parents), print your results, or export them as CSV.

## Install

You need [Claude Code](https://claude.com/claude-code) (or another agent that runs skills locally), Python 3.8+, and a web browser.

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

**Claude.ai:** you can upload `skills/test-prep` (zipped) under Settings → Capabilities → Skills. Claude.ai can write the questions, but the interactive quiz page needs a local machine with Python, so the full loop works best in Claude Code.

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
│   ├── question-formats.md       # every question type, its JSON, writing tips
│   ├── sources.md                # trusted US sources by subject, what to avoid
│   └── rewording.md              # how follow-up rounds ask the same idea new ways
├── scripts/
│   ├── server.py                 # local-only helper (127.0.0.1) that serves the quiz
│   ├── status.py                 # tells Claude when to grade or write the next round
│   └── validate_quiz.py          # checks each quiz and mixes the topic order
└── assets/
    ├── quiz.html                 # the quiz page (no external dependencies)
    └── example/                  # a sample session with all 11 question types (plus diagrams)
```

Try the sample without Claude:

```bash
cp -R skills/test-prep/assets/example /tmp/tp-demo
python3 skills/test-prep/scripts/server.py --session /tmp/tp-demo --background --open
```

## Privacy

Everything stays on your computer. The helper listens only on `127.0.0.1`,
uses only Python's standard library, and the quiz page loads nothing from the
internet except the source links you click.

## Accuracy

Questions are written by an AI from cited sources, and mistakes are possible.
Each question links to its source, so check anything that looks off and
follow your teacher's materials when they differ.

## License

MIT. See [LICENSE](LICENSE).
