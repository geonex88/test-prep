# Reading passages (ELA, history, science reading)

Read this when a quiz needs a passage: reading comprehension, primary-source
analysis in history, or reading a short science article.

## Where passages come from

Use real, public-domain text, quoted exactly, so students practice on the
kind of writing their test uses, and so nobody's copyright is copied.

| Source | Good for | Notes |
|---|---|---|
| Project Gutenberg (gutenberg.org) | fiction, poetry, essays, speeches | US public domain. Use the plain-text edition and copy exactly. |
| National Archives (archives.gov), founders.archives.gov | founding documents, letters, speeches | Federal works are public domain. |
| Library of Congress (loc.gov) | primary sources, photos with captions, letters | Check each item's "Rights" note. |
| Federal agencies (nasa.gov, noaa.gov, nps.gov, usgs.gov, nih.gov) | informational / science text | US government works are public domain; some pages include licensed images or quotes, so skip those parts. |
| Poetry Foundation (poetryfoundation.org) | locating poems | Use only poems whose original US publication was before 1931. |

**Public domain in the US (as of 2026):** works published in the US before
1931, and works by US federal employees as part of their job. When unsure,
don't use the text.

**Don't use** passages from copyrighted textbooks, CommonLit, ReadWorks,
Newsela or released test booklets. Their texts are licensed; link the
student to them instead if useful.

## Choosing and trimming

Suggested lengths, roughly what state tests use:

| Grades | Words per passage |
|---|---|
| K-2 | 50-150 |
| 3-5 | 150-600 |
| 6-8 | 300-900 |
| 9-12, college | 400-1200 |

- Pick a self-contained excerpt (a complete scene, a full argument, one section of a speech).
- You may cut whole paragraphs; mark a cut with "[...]" on its own line. Never change words. Old spellings stay as written; add a short gloss in the question if a word is likely unfamiliar.
- Keep paragraphs separated by blank lines: the page numbers them, so questions can say "In paragraph 3".
- Older texts read harder than their grade. Fine for high school; for younger students, prefer simpler texts or shorter excerpts.

## In quiz.json

Store each passage once, under `passages`, and point questions at it:

```json
"passages": {
  "p1": {"title": "The Gettysburg Address", "author": "Abraham Lincoln", "year": 1863,
         "text": "Four score and seven years ago ...\n\nNow we are engaged in a great civil war ...",
         "source": {"title": "Library of Congress: Gettysburg Address", "url": "https://www.loc.gov/..."}}
},
"questions": [
  {"id": "r1-q04", "type": "two_part", "passage_ref": "p1", "topic": "Reading: Gettysburg Address", "...": "..."}
]
```

- `passage_ref` works on any question type. Use the plain `passage` field only for a short scenario written for one question.
- Give all questions on one passage the same `topic` ("Reading: <title>"). The order still gets mixed, and each question shows the passage again, collapsed after the first time.
- 3-6 questions per passage. Mix kinds: central idea, a detail, a word's meaning in context, the author's purpose or point of view, text structure, and at least one two_part (Part A claim, Part B evidence sentence quoted from the passage).
- Evidence choices in Part B quote the passage exactly.
- The fact-check confirms quotes match the source text word for word.
