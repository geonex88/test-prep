# test-prep-easy: practice quizzes with nothing to install

The no-install version of [test-prep](../../README.md). Ask Claude for help
studying, and the quiz arrives as one interactive page right in the chat.
It grades you, explains every miss with a cited source, and when you're done
you copy a short note back into the chat to get a new round on what you
missed, asked in different ways.

Works in Claude.ai and the Claude desktop and mobile apps with "Create and
edit files" turned on (Settings → Capabilities).

How it differs from the Claude Code version:

- No helper server: the page grades itself, and you check your own written answers against a model answer.
- The next round comes from pasting a note into the chat instead of a button that reaches Claude directly.
- Math is drawn with KaTeX from a CDN when you're online, and stays readable as text when not.

Install only one of the two versions, since both answer the same requests.

The shared files (references, scripts, quiz page) are copies of the ones in
`skills/test-prep`, kept in step by `tools/sync_easy.py`.
