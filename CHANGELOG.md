# Changes

## 1.4.0

Update the pin to `skywrights==1.4.0`. Old files in `skywrights/evals/` still pass, and no setting changes. Agents now
write change records with `skywrights record NAME`.

- `brain/retro`: a lesson for every repo is a proposal for the person, in general words. No page tells an agent to open
  an issue or post anything from its repo. A failure of the flow changes the instruction or the check that failed, not a
  brain page.
- Change records replace eval files: `skywrights record NAME` writes `skywrights/records/DATE-NAME.json` with the date,
  base commit, branch, version and run. A runner such as AI Teammate adds `runner`, `minutes`, `tokens`, `cost`,
  `turns` and `rounds` (how often `skywrights check` sent the work back). The check gives a clear message for a field with the wrong shape. Unknown stays null.
- `brain/retro:look-back`: an agent reads the records since the last look back, proposes fixes only for causes seen twice
  or one serious failure, at most seven, and checks whether earlier fixes worked.
- `brain`: a repo that already keeps decisions or terms elsewhere links to them from `index.md`.
- `review`: a change without a plan is asked whether it needed one (then "needs you"). With the request at hand, the
  reviewer splits it into "Done when" lines first.
- `review`: a bug that was already there before the change is `pre-existing`. It is listed but doesn't block.
- `skywrights/review.md` on main: the owners' own notes for the reviewer, up to 4,000 letters. docs/check.md, "The reviewer".

## 1.3.0

Update the pin to `skywrights==1.3.0`. Nothing changes unless you add `Merge: agent`.

- `Merge: agent` in `skywrights/commands.md` lets the job merge a pull request after a pass in block mode. Plans, drafts,
  "fix it" and "needs you" never merge that way. `Merge: user`, the default, changes nothing. docs/github.md, "Who merges".

## 1.2.0

Update the pin in your test workflow to `skywrights==1.2.0`. Nothing else changes unless you use the new lines.

**Evidence for the exact commit**

- The comment names the commit it is about. If the pull request got new commits while the job ran, it writes no comment
  and leaves the status on the old commit, so a slow old answer can't stand on the newer one.
- A test run counts only as a `pull_request` run on the pull request's last commit from the same repo. Push runs, runs on
  other commits and runs from forks never count. All runs are read, not only the first page; past 1,000 it's "needs you".
- `Test workflow: ci.yml, gvt-gate.yml (agent/, prompts/)`: folders in brackets mean the workflow is needed only when a
  changed file is in them. A needed workflow that didn't start is "needs you", one still running is waiting, and a failure
  of one that isn't needed is a note. An unclosed bracket is "needs you".
- The comment has an evidence table of every needed workflow, also the ones that didn't start, with the reason and a link.
  The reviewer gets the same record as data, and is told that claims in the change aren't evidence.

**The book**

- `plan`: the "Done when" lines are the tests, designed before the code, with a limit and a failure halfway too.
- `build`: write the tests from the "Done when" lines before the code, not by reading your code.
- `review`: something under "Not included" that was built, or the way the plan rejected, is a major problem.
- docs/github.md shows checks by risk as folders in `Test workflow:` plus `Protected:`.

**A judge outside the repo**

- `check --decide` can judge one pull request named by `SKYWRIGHTS_REPO` and `SKYWRIGHTS_PULL`, for a job that runs in
  another repo. With `SKYWRIGHTS_RESULT=check` it writes a check run `skywrights-judge` instead of a status: from an App
  token, no workflow in the repo can write one in its name. A live test showed that a workflow in a pull request can
  write its own status `skywrights` as "GitHub Actions".
- "Still running" is no longer listed under "To fix" when another workflow failed.

**Fewer questions**

- "Is each old test still as strict?" is asked only when an old test may have changed: a line taken out or changed, a line
  put into an old test (a skip, an early return), or a second test with an old test's name. New tests and imports added to
  an old test file no longer ask it.

**Plan approval**

- The yes to a plan is a code owner's approving review on its last commit. On a pull request with only plans, the check reads
  CODEOWNERS and the rules of the main branch, and names what's missing: a code owner for the plan, required code owner
  review, dismissing stale approvals. Approval of the last push isn't asked, so your own pull requests can merge. A note
  in report mode, "needs you" in block mode.
  docs/github.md has the steps.

## 1.1.0

After `uv tool upgrade skywrights`, run `skywrights init` in each repo: it adds the brain's empty start.

**The repo's brain**

- `skywrights init` adds `skywrights/brain/`: an empty `index.md` and `raw/README.md`. It never writes over a page.
- A new book page, `brain`, says how the brain is built and when to read, write and update a page. `plan`, `debug` and
  `review` point to it.
- `skywrights search` also searches the pages of the repo's brain.
- `check` reads changed brain pages: a header with `type`, `description` and `sources`, at most 80 lines, a line in
  `index.md`, and links and `files` that exist. Brain pages need no plan; the reviewer is asked about each one, and about
  pages whose code changed while they didn't.
- A deeper page, `brain/retro`, for when a change is finished: three questions, where each lesson goes (a brain page, or an
  issue that proposes a change to the book), and one eval file per change in `skywrights/evals/`. `check` asks that an
  eval file is JSON with `task` and `date`; eval files need no plan.
- A new page, `tools`: codeintel, pyrepnix and repnix, with pinned versions, links, and when to use each.

**The book**

- Two new pages. `agents`: when to start a second agent (one writer; helpers only read; search helpers, cause helpers,
  a second reviewer from another model). `agents/flows`: five flows of agents, each with when, the order of agents with
  links to the pages, and when to leave it: quick fix, unclear change, large feature (planner with po, designer and
  architect consultants), stuck bug, risky change.
- `plan` asks five questions every plan answers as "Done when" lines: an old page still open, two at the same time, what
  counts as one event, editing what was created, and a test for every grouping or sort key. A large feature points to
  the consultants' flow.

**The check**

- When the reviewer didn't run, the comment says **Review: not done** and the status ends in `NOT REVIEWED`.
- `skywrights check --review` starts a fresh reviewer on your own computer, on what is committed. For repos where the job on
  GitHub has no key.
- `Test file:` in `commands.md` runs each new test file alone on the main branch's code, so one weak file can't hide behind
  one that can't load.
- A test run that takes longer than `Test minutes:` (default 30) is stopped with everything it started, and the reviewer
  is asked whether a test can wait forever.

## 1.0.1

What two real tasks showed. After `uv tool upgrade skywrights`, run `skywrights init` in each repo to bring it up to date.

- In a plan's list of files, `` `a.py` (protected) and `b.py`: why `` approves both files. Before, the second one was dropped
  without a word. In a plan's pull request, the check also names files that look approved but aren't.
- The message about a missing reviewer's key names both keys that work for Claude.
- `check` doesn't ask you to run the tests when only a plan changed.
- The book says more about old pages that are still open, tests that hang now and then, private links, and what to do when
  nobody can answer.

## 1.0.0

Skywrights starts again, much smaller. The engine that ran agents step by step is gone. What stays is what helped: good
instructions, and an outside check.

**New**
- The book: nine pages for agents, with contents, sections and a search. `book`, `get`, `search`.
- The check: files and plan, two test comparisons, and a fresh reviewer. `check`.
- A job on GitHub that starts after your own tests and never runs the change.
- `init` sets up a repo for Claude Code and Codex at once.

**Gone**
- Modes, tickets, stories, roles, builders, and running or resuming an agent from the command line.
- The Claude Code plugin and the Codex adapter. `AGENTS.md` does that job now.
- `.skywrights/` in your repo, and every `SKYWRIGHTS_*` setting. `init` names what the old version left behind.
- Python 3.9 and 3.10, and Windows.

**Stay on the old version** if you need `run --ci`: `uv tool install skywrights==0.78.0`. Its code is under the tag `v0.78.0`.

`feature-flow-cli` on PyPI was only a pointer to this package. It isn't updated any more, so install `skywrights`.
