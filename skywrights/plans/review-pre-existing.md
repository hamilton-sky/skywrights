# Plan: old bugs don't block, and a repo can tell its reviewer what matters there

## Goal

A reviewer can report a bug that was already there before the change without blocking it, and a repo's owners can give
the reviewer short notes of their own in `skywrights/review.md`, read from main.

## Done when

1. `review.SHAPE` accepts the severity `pre-existing`, and `review.read` of an answer whose only problem is
   `pre-existing` gives pass, with the problem in the notes as `pre-existing: WHERE: ...`. A test in
   `tests/test_decide.py` shows it (committed red first).
2. Still works: one `major` or `blocker` next to a `pre-existing` problem still gives fix it (test).
3. `uv run skywrights get review:report` explains `pre-existing`: already in the code before this change, and the change
   doesn't make it worse or reachable. If the change makes it reachable, it's the change's bug, rated as such.
4. With `skywrights/review.md` on main, the reviewer's prompt contains it after the book pages and before the change,
   marked as the owners' notes for this repo. A test shows it.
5. A `skywrights/review.md` that exists only in the change, not on main, is not in the prompt (test). The notes come from
   main, like `commands.md`.
6. No `skywrights/review.md`: the prompt is the same as today (test).
7. Limit: notes longer than 4,000 letters are cut there, the prompt says they were cut, and the comment gets a "Good to
   know" line naming the file (test).
8. Still works: `uv run pytest -n auto` and `uv run ruff check . && uv run ruff format --check .` pass, and
   `review` stays under 480 words.

## Files

- `src/skywrights/review.py`: `pre-existing` in `SHAPE`; it doesn't make the word fix it in `read`; `prompt` takes the
  repo's notes.
- `src/skywrights/decide.py`: `_review` reads `skywrights/review.md` from main, cuts it at 4,000 letters, adds the note.
- `src/skywrights/pages/review.md`: the `pre-existing` line under "How serious each problem is", words in its index line.
- `tests/test_decide.py`: the tests from lines 1, 2 and 4 to 7.
- `docs/check.md`: one paragraph on `skywrights/review.md`.
- `CHANGELOG.md`: two lines under "Unreleased". No version number changes.

## Not included

- Re-reviewing only what changed since the last round, and not repeating findings: needs the job to read its own earlier
  comment. A later plan, once `rounds` in the change records shows how often it happens.
- Replaying past bugs against the reviewer: a bigger, separate plan.
- `skywrights init` writing an empty `review.md`: an empty file teaches nothing. The docs say how to add one.
- Old page, two at once, one event, edit after create: no screen, no stored data. Failure halfway: an unreadable
  `review.md` is treated as missing, the review still runs with the book alone.

## The way chosen, and one rejected

Chosen: one more severity the reviewer picks itself, and one protected file from main put into the prompt. Both reuse
what is there.
Rejected: letting `commands.md` carry review lines. It holds one-line settings; prose notes there would be hard to read
and to cut safely.
