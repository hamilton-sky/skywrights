# Plan: lessons never leave the repo

## Goal

An agent in a private repo can finish its look back without publishing anything from that repo: a lesson for every repo
becomes a generic proposal that the person reads and decides to send, or not.

## Done when

1. `uv run skywrights get brain/retro:lessons` says that a lesson true for every repo is a proposal for the person, in the
   hand-back under "For the book", with: the page and section (such as `brain/retro:eval`), the line to change, the new
   line, and the kind of failure in general words.
2. The same section says: no names, ticket ids, code, paths, quotes or data from the repo; never open an issue, post or send
   it yourself; the person decides whether it leaves the repo.
3. A new test in `tests/test_book.py` fails on today's main (committed red first) and passes after: no page links to an
   issue tracker or tells the agent to open an issue, and `brain/retro:lessons` contains "Never open an issue".
4. Still works: `uv run pytest tests/test_book.py` passes, so `brain/retro` stays under 850 words, every section keeps its
   `index` line, and `skywrights search "lesson learned"` still leads to `brain/retro:lessons`.
5. Still works: a lesson true only for this repo still goes to a brain page, and one true for nobody is left out (those two
   lines don't change).
6. `uv run pytest -n auto` and `uv run ruff check . && uv run ruff format --check .` pass.

## Files

- `src/skywrights/pages/brain/retro.md`: rewrite the "True for every repo" line of `#lessons`; add "proposal for the book,
  private repo" words to `index lessons`.
- `tests/test_book.py`: the new test from line 3.
- `CHANGELOG.md`: an "Unreleased" note. No version number changes.

## Not included

- The eval file fields, the look back and fix state: later plans (gaps 2 to 6).
- A check in `rules.py` that looks for leaks: the leak happens outside the repo, in an issue, where no check of this repo
  runs. The page is the only place that reaches the agent at that moment.
- Limit, empty input, failure halfway, old page, two at once: this changes page text only. There is no input, no state and
  no screen.
- Where proposals are collected over many changes: the look back plan decides.

## The way chosen, and one rejected

Chosen: one line in the page, and a test that keeps every page from sending agents to an issue tracker again.
Rejected: keep the issue link but say "only in a public repo". An agent can't reliably tell whether a repo is public, a
public repo can still hold a customer's ticket text, and the person loses the choice. Writing for the person costs one
copy and paste.
