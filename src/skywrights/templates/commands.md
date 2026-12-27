# Commands and rules of this repo

Agents read this before they plan or build. `skywrights check` reads the lines that start with a name and a colon.

Test: {test}
Test workflow: {workflow}
Test file: <one test file, such as npx vitest run {file}>
Protected: <folders and files that need your yes, such as migrations/, src/auth/>
Reviewer: claude
Mode: report
Merge: user

- **Test** runs all tests from the top of the repo.
- **Test file** runs one test file. `{file}` stands for its name. Optional.
- **Test workflow** is the file in `.github/workflows/` that runs them on every pull request. Name more with commas. A
  file with folders in brackets is needed only when a file in them changes:
  `ci.yml, e2e.yml (web/), gvt-gate.yml (agent/, prompts/), security.yml (src/auth/)`. Folders that need your yes too go
  under **Protected**.
- **Protected** files change only when an approved plan names them.
- **Reviewer** is `claude` or `codex`, and a model after it if you like.
- **Mode** is `report`, which blocks nothing, or `block`.
- **Merge** is `user`: you merge. With `agent`, the job merges a code change after a pass in block mode. Plans, drafts,
  "fix it" and "needs you" never merge that way.
