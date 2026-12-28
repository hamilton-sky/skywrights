# Set up GitHub

`skywrights init` writes the job. These steps are yours, because an agent shouldn't be able to do them.

## 1. The reviewer's key

1. In the repo, open **Settings, Environments** and make one called `skywrights`.
2. Under **Deployment branches and tags**, allow only the main branch. A pull request can't use the key then.
3. Add one secret:
   - `CLAUDE_CODE_OAUTH_TOKEN` to use your Claude subscription. `claude setup-token` makes one.
   - or `ANTHROPIC_API_KEY` for a Claude API key.
   - or `CODEX_API_KEY`, with `Reviewer: codex` in `skywrights/commands.md`. Then run `skywrights init` again.

Without a key everything else works, and the review says "needs you". One review may cost up to 5 dollars with a Claude API
key. Then it stops.

## 2. Your test workflow

It needs these lines. If your main branch has another name, write that name.

```yaml
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
permissions:
  contents: read
jobs:
  test:
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      # your own steps: install, test
      - run: pipx run skywrights==1.2.0 check --tests
        if: github.event_name == 'pull_request'
```

- **`branches: [main]` under `pull_request:`**, with only your main branch in it. Without it, an agent can open a second pull request
  from the same commit into an easier branch, and that green result counts here too.
- **`permissions: contents: read`** in every workflow that runs on pull requests. The change's own code runs there. With more
  rights it could set the status `skywrights` itself.
- **No `paths` filter** in the first workflow of `Test workflow:`. The deciding job starts when it ends, so it has to run on
  every pull request.

### More workflows, and the ones needed only sometimes

```
Test workflow: ci.yml, gvt-gate.yml (agent/, prompts/), e2e.yml (web/)
```

Each one counts only as a `pull_request` run on the pull request's last commit, from this repo. A `push` run, a run on the
merge commit or on an older commit is never evidence. A file with folders in brackets is needed only when a changed file is
in them. If it has its own `paths:` filter, that filter must cover at least those folders. A needed workflow that never
started for the commit is "needs you", never a pass, and one still running is "waiting". Every needed workflow is in the
comment's evidence table, also the ones that didn't start.

Checks by risk are folders, not scores. One example:

| Change | Needed | Line |
|---|---|---|
| only docs | `ci.yml` | always |
| the screens | `ci.yml`, `e2e.yml` | `e2e.yml (web/)` |
| the agent or its prompts | `ci.yml`, `gvt-gate.yml` | `gvt-gate.yml (agent/, prompts/)` |
| sign-in | `ci.yml`, `security.yml`, and your yes | `security.yml (src/auth/)`, and `Protected: src/auth/` |

A workflow that waits for an outside run, such as GVT, must end only after that run ended, and fail when its results are bad.
A step that only starts the run and ends green would be a pass the check can't see through.

## 3. An account for the agent

Give the agent its own GitHub account, or its own token, that can push branches but **can't change workflows and isn't an
admin**. With your login:

- GitHub can't tell your yes from the agent's.
- An agent that may change workflow files can write a workflow that sets the status `skywrights` itself.

## 4. When the answers are right: let it block

1. In `skywrights/commands.md`, set `Mode: block`.
2. Under **Settings, Rules**, make a rule for the main branch. Require a pull request, require the status `skywrights` from
   **GitHub Actions**, and require branches to be up to date.
3. Don't give yourself a bypass, or use it knowingly.

In a private repo, required checks need GitHub Pro or higher. Without it, the status and the comment still show up.

Then also set, under **Settings, General, Pull Requests**, that a squash merge keeps the commit messages. The line `Plan: ...`
has to reach the main branch, or a plan could be used twice.

## A forged status, and the judge

A workflow added in a pull request can write the status `skywrights` with its own `GITHUB_TOKEN`, and GitHub shows it
as "GitHub Actions" like the real one. A rule can't tell them apart. So either the agent's account can't push workflow
files (see 3), or a judge in another repo decides: it runs `check --decide` with `SKYWRIGHTS_REPO`, `SKYWRIGHTS_PULL`
and `SKYWRIGHTS_RESULT=check` and a GitHub App's token, and the rule requires the check `skywrights-judge` from that
App. The other name keeps it apart from a status `skywrights` in the rule's list of checks.

## 5. Plan approval

The yes to a plan is a code owner's approving review on the plan's last commit. GitHub enforces that, not Skywrights:

1. On the main branch, add `.github/CODEOWNERS` with a line such as `skywrights/plans/ @you`.
2. In the rule for the main branch, require a pull request with **Require review from Code Owners** and **Dismiss stale
   pull request approvals when new commits are pushed**. Leave **Require approval of the most recent reviewable push**
   off: with it, nobody can approve your own last push, so your own pull requests never merge. Code merges once the
   check passes, and only plans need your yes.
3. Don't give the agent's account a bypass, and let agents work only with their own account or App, never with yours:
   an agent holding your token could push to an agent's plan and then approve it in your name.

On a pull request with only plans, the check reads the rules and CODEOWNERS from the main branch. If anything is missing, it
says what: a note in report mode, "needs you" in block mode, also when GitHub's rules can't be read. It can't see who
may bypass a rule, so step 3 stays yours.

## 6. Who merges

`Merge: user` (the default) means you merge. With `Merge: agent` in `skywrights/commands.md` on the main branch, the
job merges a pull request itself after a pass in block mode. It never merges a plan, a draft, "fix it" or "needs you", and
it merges only the commit that passed: if the head moved, GitHub refuses. `skywrights/` is protected, so an agent can't
turn this on in its own change. The job's token needs **Contents: write**: in `skywrights.yml`, `contents: write`;
for a judge, its App's Contents permission.

## When there is no new answer

The answer comes when your tests end. If you change only the description or the target branch of a pull request, run the tests
again. Merge queues aren't supported yet.
