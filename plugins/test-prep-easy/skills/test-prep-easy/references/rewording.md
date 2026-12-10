# Writing round 2 and later: same idea, new angle

The goal of a follow-up round is to check that the student understands the
idea itself rather than remembering how a question was worded last time. A
question in round 2 should be one the student could answer only if they
really understood what they missed.

## What goes into the next round

Run `status.py` when the phase is `next_requested` (in the no-install version, `import_note.py` prints the same summary). It lists `missed` (with
the student's wrong answer) and `correct`, and gives `requested_count`.

Students can mark each answer Sure / Unsure / Guessing, which changes what
counts:
- `lucky_guess` (right, but guessing) is listed under `missed`: they don't know it yet.
- `confident_miss` (wrong, but sure) is the most important kind of miss: they hold a wrong idea. Give it 2 questions, aim a distractor squarely at their wrong answer, and make the rationale name the mix-up.
- `shaky` (right, but unsure) concepts in `correct` are the best picks for review slots.

Fill the round in this order; the validator checks each rule:

1. **Review slots first: about 20% of the round** (at least 1, rounded: 2 of 10, 4 of 20) go to concepts the student got fully right. Pick ones that were hard, possibly lucky guesses (multiple choice on a hard idea), or connected to a missed concept. Retrieval of things you already know is what makes them stick, so these slots aren't optional.
2. **Every missed concept gets at least 1 question** (partial credit counts as missed). Use the exact `concept` names from the earlier round.
3. **Spend what's left on the misses that matter most**: a second question for concepts missed outright (score 0) or central to the unit, then a third angle on the worst ones.
4. **Hit `requested_count` exactly.** If the count is too small to fit steps 1 and 2, keep step 2 (every miss once) and give review whatever is left. If it's larger than all of the above, add new questions on neighboring concepts from the same topics.
5. Topics stay mixed (`--fix-order`).

Set `based_on` to the earlier question's id and `angle` to the angle you used,
so the next round can pick a *different* angle again.

## Angles

Pick an angle the student hasn't seen for that concept (look at `angle` on
earlier questions). Changing the format as well helps a lot: a concept missed
as multiple choice could come back as fill-in-the-blank or short answer.

| Angle | Ask it like this | Example (osmosis) |
|---|---|---|
| `definition` | term → meaning | "What is osmosis?" |
| `reverse` | meaning → term | "What is the movement of water across a membrane called?" |
| `example` | which one is an example | "Which of these is an example of osmosis?" |
| `non_example` | which one is NOT an example | "Which of these is NOT osmosis?" |
| `apply` | a new, real-life situation | "Why do salted cucumbers turn into limp pickles?" |
| `predict` | what will happen if... | "A red blood cell is put in pure water. What happens to it?" |
| `cause_effect` | why does / what causes | "What causes water to leave a cell in salt water?" |
| `compare` | how are X and Y different or alike | "How is osmosis different from diffusion?" |
| `classify` | sort into groups | Sort: osmosis, active transport, diffusion, endocytosis → needs energy / no energy |
| `sequence` | order the steps or events | Order what happens to a plant cell in salt water |
| `error_analysis` | find the mistake in someone's reasoning | "Jo says osmosis moves salt into the cell. What is wrong?" |
| `data` | read a table, graph or measurement | Mass of potato slices in different salt solutions |
| `explain` | say why, in your own words | short answer: "Explain why the cell shrank." |
| `true_false_fix` | judge a statement, then fix it | "True or false: osmosis requires energy." (with correction) |
| `vocabulary_in_context` | use the term correctly in a sentence | inline_choice with hypertonic / hypotonic |

Good progressions for a missed concept:
- missed a `definition` → try `reverse`, then `example` or `apply`
- missed an `apply` → try `explain` or `cause_effect`, then a different `apply` scenario
- mixed up two terms → `compare`, `classify`, `non_example`

## Rules

- **Check every new fact against a page you open now.** A new scenario brings new facts (a dog's chromosome count, a different date, a new example organism). Open a trusted source that states each one and cite that page. Reusing a round-1 source is fine only when the fact is on that page.
- **New wording, same idea, same difficulty or a step deeper.** Don't make it easier to get it right. Do make it clearer if the first version's wording was the problem.
- **Don't reuse a scenario, example, number set or passage** from an earlier round. New numbers in math; new situations in science and history.
- **Aim distractors at the student's actual mistake.** If they picked "diffusion" for osmosis, include a choice that tests exactly that confusion, and explain it in the rationale.
- The validator rejects wording too close (80%+ similar) to any earlier round.
- Use the same `topic` names and `concept` names as earlier rounds, so progress across rounds lines up.
