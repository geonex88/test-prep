# Independent fact-check

Every quiz gets checked by a reader who didn't write it, before the student
sees it. The writer tends to see what they meant; a fresh reader sees what
the page actually says. Students study from the answer key, so a wrong key
teaches the wrong thing.

## How to run it

(Claude.ai and other places without subagents: use the separate pass of your own described below.)

**If you can start a subagent**, give a fresh one (no shared context) the
brief below, with the paths filled in. Don't tell it which questions you're
unsure about, or what you expect it to find; let it judge cold.

**If you can't**, do the pass yourself as a separate step: close your notes,
then follow the same brief question by question, opening each page again
rather than relying on memory.

Then act on `factcheck.json`:
- `confirmed`: keep the question. Copy `quote` into the question's `source.quote`.
- `wrong`: fix the answer (and explanation, rationales) to match the source, or drop the question. Re-check a fixed question.
- `unsupported`: the page doesn't state it. Find a trusted page that does and re-check, or rewrite the question to test what the page does say, or drop it.
- `ambiguous`: more than one choice could be defended, or the wording could trip a student who knows the material. Rewrite and re-check.

When every question is `confirmed`, validate with `--require-factcheck` and
publish.

## The brief (give this to the checker)

> You are fact-checking a practice quiz for students before they see it.
> Quiz: `<session>/round-N/quiz.draft.json`. Write your results to
> `<session>/round-N/factcheck.json`. Don't edit the quiz.
>
> For **every** question:
> 1. Work out the claim the answer key depends on (e.g. "osmosis is the diffusion of water across a membrane", "the Senate confirms Supreme Court justices", "46").
> 2. Open the cited `source.url` (and any in `sources`). Find where it supports or contradicts that claim. Use your web fetch tool; don't answer from memory.
> 3. Check the question as a student would: is exactly one answer defensible (or exactly the listed set, for select-all)? Are the wrong choices actually wrong? Are the `accepted answers` / `key_points` correct and complete enough? Is anything misleading or out of date?
> 4. Give a verdict: `confirmed`, `wrong`, `unsupported`, or `ambiguous`.
>
> Write JSON like this, one entry per question id:
> ```json
> {"checked_at": "2026-12-10T10:00:00",
>  "questions": {
>    "r1-q01": {"verdict": "confirmed", "quote": "Osmosis is the diffusion of water through a semipermeable membrane", "note": ""},
>    "r1-q02": {"verdict": "wrong", "quote": "...", "note": "Source says 3 Na+ out, 2 K+ in; key has it reversed."},
>    "r1-q03": {"verdict": "unsupported", "quote": "", "note": "Page doesn't mention chromosome counts for dogs."},
>    "r1-q04": {"verdict": "ambiguous", "quote": "...", "note": "Both B and D are defensible because..."}
>  }}
> ```
> `quote` is a short exact excerpt (under 30 words) from the source that
> backs the answer. Leave it empty if there isn't one. Be strict: if you're
> not sure the source supports it, it's `unsupported`. Finish by reporting
> how many of each verdict you found.
