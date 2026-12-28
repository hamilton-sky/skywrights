---
type: Prompt
title: Look back on a finished change
description: When the review passed, or when you stopped a change: what you learned, and how it went
not_for: work that is still going. Finish it, or stop it, first
index when: retro; looking back; change finished; hand back, before you
index lessons: lesson learned > where it goes; book, improving the; proposal for the book; private repo, lesson from a; surprise during the work; flow failure; instruction skipped; check let it through
index record: change record; eval file; measuring a change; tokens, cost and time, recording; records folder; evals folder
index look-back: look back over many changes; pattern across changes; repeated cause; did a fix work; fix came back; evals > reading them; is the brain worth it; is the book worth it
---

**Two minutes, three questions, one file. Not a diary.**

## When {#when}
After the review passed, before you hand back. Also when you stopped a change, because that teaches the most.

## Three questions, and where each answer goes {#lessons}
1. What surprised you?
2. What cost the most time?
3. What would have saved it?

Put each answer in one place:
- **A fact about this repo's code** ("the browser test hangs when the app closes"): a brain page (`skywrights get brain:write`), in the same pull request.
- **A failure of the flow** ("the plan was skipped although the goal was unclear", "the check let a skipped test through"): not a brain page, because a page that describes it fixes nothing. Propose a change to the instruction or the check that failed: the repo's `skywrights/commands.md` or `AGENTS.md` through a plan, or the book as below.
- **True for every repo:** a proposal for the book, written for the person in your hand-back under "For the book": the page and section (such as `brain/retro:record`), the line you'd change, your new line, and the kind of failure in general words. No names, ticket ids, code, paths, quotes or data from this repo. Never open an issue, post or send it yourself. The person decides whether it leaves the repo. Don't edit the book in your repo.
- **True for nobody else:** leave it out.

## One change record for each change {#record}
Run `skywrights record NAME`, where NAME is the plan's name, or a short name for a small fix. It writes `skywrights/records/DATE-NAME.json` with what a program knows: `date`, `base_commit` (where the branch left main, so the rules and the brain it ran under), `skywrights` (the book's version), `branch`, and `run` when it runs in a job on GitHub. Everything else starts as `null`.
Fill in only what needs your judgement:

```
"plan": "skywrights/plans/zero-results.md",
"book": ["plan", "debug"],
"brain": ["skywrights/brain/gotchas/browser-tests-hang.md"],
"lessons": ["skywrights/brain/decisions/old-admin-page.md"]
```

- `book` and `brain`: the pages you opened. `lessons`: the pages you wrote or changed.
- `runner`, `minutes`, `tokens`, `cost`, `turns`, `rounds` (how often `skywrights check` sent the work back before the push): only a program that started you, such as AI Teammate, fills these in, from what it saw. Never estimate them. Without such a runner they stay `null`.
- `pr`: the number, when you know it. Otherwise the branch leads to it.
- The judge's answer, the comments and the merge are on the pull request, not in the file.

A number you don't know is `null`. Never guess one. One file for each change, so two pull requests never change the same file. Older files in `skywrights/evals/` still count.

## The look back over many changes {#look-back}
A person or a schedule starts it. Change nothing without a yes.
1. Read the newest `skywrights/records/*-look-back.json` (none yet: start from the oldest record), then every record made since. Fewer than three new ones: say so and stop.
2. Open the pull request and the run only of the changes that went badly: sent back, stopped, or changed by a person later.
3. Read what people changed or commented after the agent was done. That shows what the flow missed.
4. Name each cause in a few words. Propose a fix only for a cause seen in two or more changes, or for one serious failure, such as a bug that the reviewer passed. List single cases, one line each, with no fix.
5. Check the earlier fixes. For each one marked `applied`: did its cause come back in a change that ran with the fix, meaning a `base_commit` that contains its commit, or a `skywrights` version that has it? No: `worked`. Yes: `came back`, and propose to replace that fix. Never add a second rule on top.
6. At most seven proposals. Each with its evidence (the records and pull requests) and the exact file and line to change. Nothing found: say so.
7. Write `skywrights/records/DATE-look-back.json` in its own pull request:

```
{"task": "look-back", "date": "2027-01-15",
 "records": ["skywrights/records/2027-01-10-settings-screen.json"],
 "fixes": [{"cause": "no test for an empty list", "file": "skywrights/commands.md",
            "state": "proposed", "commit": null}]}
```

`state` is `proposed`, `applied` (with the `commit` or version that made it), `worked` or `came back`. A page nobody opened in ten changes is a candidate to delete.
