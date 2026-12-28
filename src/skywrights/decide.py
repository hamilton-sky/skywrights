"""The job that decides, on GitHub. It starts after the repo's own tests, from the main branch, and it never runs the
change. It reads Git and GitHub's own record, starts the reviewer, and puts one status and one comment on the pull
request."""

import json
import os
import re
import subprocess
import time
from itertools import takewhile
from urllib.parse import urlencode

from skywrights import compare, review
from skywrights.repo import COMMANDS, Problem, Repo, needed_when, settings
from skywrights.rules import FIX, LOCK, NEEDS, PASS, Answer, look, matches

MARK = "<!-- skywrights -->"
ASKS = {
    compare.OLD: "The main branch's tests fail on the new code. Does the plan ask for that change in behavior?",
    compare.NEW: "The new tests also pass without the change. What do they prove?",
    compare.HUNG: "A test run didn't finish in time. Can a test wait forever? Does each have a time limit?",
}
FOUND = {PASS: "nothing serious found", FIX: "found something to fix", NEEDS: "couldn't tell everything"}
LONG = 20_000  # letters of the changes in lock files that the reviewer still gets to read
CHANGE_PLAN = (
    "If a file has to be in the plan: change the plan in its own pull request, merge it, then update this branch "
    "from the main branch."
)


def github(path, send=None, method=None):
    command = ["gh", "api", path] + (["--input", "-"] if send else []) + (["--method", method] if method else [])
    text = json.dumps(send) if send else None
    for wait in (0,) if send else (0, 2, 8):  # asking again does no harm, sending twice does
        time.sleep(wait)
        done = subprocess.run(command, input=text, capture_output=True, encoding="utf-8", errors="replace")
        if not done.returncode:
            break
    if done.returncode:
        raise Problem("GitHub didn't answer: " + review.hide(done.stderr.strip()[-200:]))
    return json.loads(done.stdout or "null")


def mode(commands):
    """(does it only report, what is wrong with the line)"""
    word = commands.get("Mode", "report").split()[0].lower()
    return word == "report", "" if word in ("report", "block") else f"`Mode: {word}` isn't known. Use report or block"


def merger(commands):
    """(who merges after a pass, what is wrong with the line). `Merge: agent` lets the job merge a code change it
    passed. It comes from the main branch, where skywrights/ is protected, so an agent can't turn it on for itself."""
    word = (commands.get("Merge", "user").split() or ["user"])[0].lower()
    return word, "" if word in ("user", "agent") else f"`Merge: {word}` isn't known. Use user or agent"


def only_for(text, branch):
    """Does this workflow run only for pull requests into this branch? If not, the agent can open a second pull request
    from the same commit into a branch where the tests are easier, and that result would count here too."""
    lines = [kept for line in (text or "").splitlines() if (kept := re.sub(r"(^|\s)#.*", "", line).rstrip())]
    for number, line in enumerate(lines, 1):
        if start := re.match(r"""(\s*)["']?pull_request["']?:\s*(\{.*)?$""", line):
            inside = start[2] or "\n".join(takewhile(lambda line: line.startswith(start[1] + " "), lines[number:]))
            found = re.search(r"""(?m)(?:^\s*|[{,]\s*)["']?branches["']?:(.*(?:\n\s*-.*)*)""", inside)
            named = re.findall(r"[^\s,\[\]{}'\"-][^\s,\[\]{}'\"]*", found[1]) if found else []
            return named == [branch]
    return False


RUNS_PAGES = 10  # pages of 100 workflow runs for one commit. More than that can't be read whole


def pages(call, path, key):
    """Every item of a list that GitHub gives out in pages of 100. A list that can't be read whole is a Problem."""
    found = []
    for page in range(1, RUNS_PAGES + 1):
        part = call(f"{path}&per_page=100&page={page}")
        found += part[key]
        if len(part[key]) < 100 or len(found) >= part.get("total_count", len(found) + 1):
            return found
    raise Problem(f"GitHub has more than {RUNS_PAGES * 100} {key.replace('_', ' ')} for this commit")


def needed(rule, changed):
    """(is this workflow needed, why) for the files that changed."""
    name, paths = rule
    if not paths:
        return True, "always"
    hit = next((path for path in changed if matches(path, paths)), None)
    if hit:
        return True, f"{hit} changed"
    return False, "not needed: nothing in " + ", ".join(paths) + " changed"


def tests(repo, sha, rules, call=github, changed=()):
    """(word, what GitHub's record says, flags, rows). The word is "" while a needed workflow still runs. The flags are
    None when the two comparisons didn't run. A row is (workflow, why it's needed, what happened, link) for the
    evidence table. Only runs for the pull request's own head commit count, started by `pull_request` in this repo."""
    rules = [(rule, []) if isinstance(rule, str) else rule for rule in rules]
    if not rules:
        return NEEDS, [f"{COMMANDS} has no `Test workflow:` line"], None, []
    runs = pages(call, f"repos/{repo}/actions/runs?head_sha={sha}&event=pull_request", "workflow_runs")
    rows, waiting, failed, unsure, done = [], [], [], [], []
    for name, paths in rules:
        need, why = needed((name, paths), changed)
        mine = [
            r
            for r in runs
            if r["path"].split("@")[0] == f".github/workflows/{name}"
            and r["head_sha"] == sha
            and r.get("event", "pull_request") == "pull_request"
            and (r.get("head_repository") or {}).get("full_name", repo) == repo
        ]
        run = max(mine, key=lambda r: (r["run_number"], r["run_attempt"]), default=None)
        if not run:
            state, link = "didn't start for this commit", ""
        else:
            link = f"[run {run['id']}, attempt {run['run_attempt']}]({run['html_url']})"
            state = "still running" if run["status"] != "completed" else _ended(run["conclusion"])
        rows.append((name, why, state, link))
        if not need:
            continue
        if not run:
            unsure.append(f"{name} is needed ({why}), but didn't start for this commit. Check its `on:` and `paths:`")
        elif run["status"] != "completed":
            waiting.append(f"{name} is still running")
        elif run["conclusion"] == "failure":
            failed.append(f"{name} failed: {run['html_url']}")
        elif run["conclusion"] != "success":
            unsure.append(f"{name} ended as {run['conclusion']}: {run['html_url']}")
        else:
            done.append(run)
    if not any(needed(rule, changed)[0] for rule in rules):
        unsure.append("no test workflow is needed for these files. Give one workflow in `Test workflow:` no brackets")
    if waiting and not failed:
        return "", waiting + unsure, None, rows
    if unsure or failed:
        return (NEEDS if unsure else FIX), unsure + failed, None, rows
    flags = None
    for run in done:
        for job in pages(call, f"repos/{repo}/actions/runs/{run['id']}/jobs?filter=latest", "jobs"):
            notes = call(f"repos/{repo}/check-runs/{job['id']}/annotations?per_page=100")
            said = {n["message"] for n in notes if n["title"] == compare.TITLE}
            # Only these fixed sentences are taken over. The rest of what a test job prints is the change's own word.
            if compare.DONE in said:
                flags = (flags or []) + [flag for flag in ASKS if flag in said]
    return PASS, ["the tests passed"], flags, rows


def _ended(conclusion):
    return {"success": "passed", "failure": "failed"}.get(conclusion, f"ended as {conclusion}")


def evidence(sha, rows):
    """The evidence table for the comment. Names of changed files come from the change, so no cell can break a line
    or a column."""
    if not rows:
        return []
    cell = lambda text: " ".join(str(text).split()).replace("|", "\\|")[:200]  # noqa: E731
    table = [f"**Evidence for commit `{sha}`** (GitHub's record of `pull_request` runs)", ""]
    table += ["| Workflow | Needed | Result | Run |", "|---|---|---|---|"]
    table += [
        f"| `{cell(name)}` | {cell(why)} | {cell(state)} | {cell(link) or '-'} |" for name, why, state, link in rows
    ]
    return ["", *table]


def facts(sha, rows):
    """The same record for the reviewer, as plain lines."""
    lines = [f"{name}: needed: {why}. Result: {state}. {link}".strip() for name, why, state, link in rows[:30]]
    return f"commit {sha}, `pull_request` runs only\n" + "\n".join(" ".join(line.split())[:300] for line in lines)


CODEOWNERS = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")  # where GitHub looks, in this order
GUARDS = (
    ("require_code_owner_review", "a review from a code owner"),
    ("dismiss_stale_reviews_on_push", "dismissing approvals when new commits are pushed"),
)  # approval of the last push isn't asked: then nobody could merge the owner's own pull requests


def owners(text, path):
    """The owners of a file, by the last line of CODEOWNERS that matches it, as GitHub reads it."""
    found = []
    for line in (text or "").splitlines():
        parts = line.split("#", 1)[0].split()
        if parts and _owns(parts[0], path):
            found = parts[1:]
    return found


def _owns(pattern, path):
    if pattern in ("*", "**"):
        return True
    anchored = "/" in pattern.rstrip("/")
    shape = re.escape(pattern.strip("/")).replace(r"\*\*", "\0").replace(r"\*", "[^/]*").replace("\0", ".*")
    return bool(re.fullmatch(("" if anchored else "(.*/)?") + shape + "(/.*)?", path, re.S))


def approval(repo, branch, git, main, plans, call=github):
    """What is missing for GitHub itself to make a code owner's approval of a plan's last commit the yes. Without it
    an agent that can merge could merge its own plan, or an old approval could stay on a changed plan."""
    text = next((found for name in CODEOWNERS if (found := git.show(main, name)) is not None), None)
    unowned = [plan for plan in plans if not owners(text, plan)]
    missing = ["a code owner for " + ", ".join(unowned) + " in CODEOWNERS on the main branch"] if unowned else []
    try:
        rules = call(f"repos/{repo}/rules/branches/{branch}?per_page=100")
    except Problem:
        return missing + ["GitHub's rules for the main branch, which couldn't be read"]
    asked = [rule.get("parameters") or {} for rule in rules or [] if rule.get("type") == "pull_request"]
    return missing + [
        f"a rule for {branch} that requires {words}" for key, words in GUARDS if not any(a.get(key) for a in asked)
    ]


def decide(git, repo, pull, call=github, ask=review.ask):
    """(word, lines for the comment, report only) for one open pull request. The word is "" while it has to wait."""
    main, sha = git.main(), pull["head"]["sha"]
    commands = settings(git.show(main, COMMANDS))
    report, wrong = mode(commands)
    if (pull["head"]["repo"] or {}).get("full_name") != repo:
        answer = Answer(needs=["it comes from someone else's copy of the repo, so no review was started"])
        return NEEDS, _lines(answer), report
    if not git.commit(sha):
        return "", ["a newer commit replaced this one"], report

    answer, rules = look(git, main, sha), needed_when(commands)
    changed = [path for _, path in git.changes(git.base(main, sha), sha)]
    word, said, flags, rows = tests(repo, sha, rules, call, changed)
    if not word:
        return "", said, report
    files = [name for name, _ in rules]
    for problem in (wrong, merger(commands)[1]):
        if problem:
            answer.needs.append(problem)
    texts, branch = [git.show(main, f".github/workflows/{name}") or "" for name in files], main.split("/", 3)[-1]
    if answer.free:
        plans = [path for kind, path in git.changes(git.base(main, sha), sha) if kind != "D"]
        missing = approval(repo, branch, git, main, plans, call)
        (answer.notes if report else answer.needs).extend(
            "an approval of this plan isn't enforced by GitHub yet. Missing: " + what + ". See docs/github.md, "
            '"Plan approval"'
            for what in missing
        )
    if not all(only_for(text, branch) for text in texts):
        (answer.notes if report else answer.needs).append(
            f"the test workflow has to run only for pull requests into {branch}. Under `pull_request:`, add "
            f"the line `branches: [{branch}]`"
        )
    if word != PASS:
        (answer.fix if word == FIX else answer.needs).extend(said)
    elif flags is None:
        promised = any("check --tests" in text for text in texts)
        (answer.needs if promised else answer.notes).append("the two test comparisons didn't run")
    else:
        answer.ask += [(ASKS[flag], []) for flag in flags]

    unneeded = [name for name, why, state, _ in rows if why.startswith("not needed") and state == "failed"]
    answer.notes += [f"{name} failed, but it isn't needed for these files" for name in unneeded]
    reviewed, found, asked = "**not done**, because of the points below", [], answer.ask
    if answer.free:
        reviewed = "not needed"
    elif word == PASS and (report or answer.word == PASS):
        record = facts(sha, rows)
        verdict, found, problem = _review(git, main, pull, answer, record, commands.get("Reviewer", "claude"), ask)
        reviewed, asked = ("not finished, see below", answer.ask) if problem else (FOUND[verdict], [])
        if problem:
            reviewed = "**not done**, see below"
            answer.needs.append("the review: " + problem)
        elif verdict == FIX:
            answer.fix.append("the reviewer found a problem. See below")
        elif verdict == NEEDS:
            answer.needs.append("the reviewer couldn't tell. See below")
    head = [
        "- Plan: " + (answer.plan or "none"),
        "- Tests: " + (said[0] if word == PASS else "see below"),
        "- Review: " + reviewed,
    ]
    return answer.word, head + _lines(answer, found, asked) + evidence(sha, rows), report


NOTES, NOTES_MOST = "skywrights/review.md", 4_000  # the owners' notes for the reviewer, from main


def _review(git, main, pull, answer, said, reviewer, ask):
    """(word, what the reviewer said, why there is no whole answer)"""
    sha = pull["head"]["sha"]
    base = git.base(main, sha)
    locks, room = [], LONG
    for path in [path for _, path in git.changes(base, sha) if LOCK.search(path)]:
        size = len(git.diff(base, sha, "--", ":(top,literal)" + path))
        if size > room:
            locks.append(path)
        else:
            room -= size
    diff = git.diff("--unified=10", base, sha, "--", ":/", *(f":(top,exclude,literal){path}" for path in locks))
    diff += "".join(f"\n{path} changed too. It's too long to show here. Look in `code/{path}`." for path in locks)
    if len(diff) > review.MOST:
        return NEEDS, [], "the change is too big for one reviewer. Split it"
    notes = git.show(main, NOTES) or ""
    if len(notes) > NOTES_MOST:
        notes = notes[:NOTES_MOST] + "\n(cut here: the rest is too long)"
        answer.notes.append(f"{NOTES} is longer than {NOTES_MOST:,} letters. The reviewer got only the start")
    author = "\n\n".join([pull["title"], pull["body"] or "", git.git("log", "--format=%B", f"{main}..{sha}")])
    raw, problem = ask(reviewer, review.prompt(answer, author, diff, said, notes), git, sha)
    if problem:
        return NEEDS, [], problem
    return review.read(raw, answer)


def _lines(answer, found=(), asked=()):
    lines = []
    for title, items in (
        ("Only you can settle this", answer.needs),
        ("To fix", answer.fix),
        ("What the reviewer said", found),
        ("Nobody answered these yet", [f"{question} {review.some(places)}".strip() for question, places in asked]),
        ("Good to know", answer.notes),
    ):
        if items:
            lines += ["", f"**{title}**", *("- " + " ".join(item.split()) for item in items[:30])]
    return lines + (["", CHANGE_PLAN] if any("plan" in need for need in answer.needs) else [])


# A required check passes on success and neutral. Report mode blocks nothing.
CONCLUSIONS = {PASS: "success", FIX: "failure", NEEDS: "action_required", "report": "neutral"}


def _unreviewed(lines):
    """Said on the status too, because nobody reads a comment when the status is green."""
    return ", NOT REVIEWED" if any(line.startswith("- Review: **not done**") for line in lines) else ""


JUDGE = "skywrights-judge"


def publish(repo, pull, word, lines, report, call=github, result=None):
    """One status, or one check run, that a rule can require, and one comment that is replaced each time. A check run
    comes from the App whose token the job has, so no workflow in the repo can write one in its name. Its name differs
    from the status, so a rule's list of checks shows it apart from a status that a workflow wrote."""
    server, run = os.environ.get("GITHUB_SERVER_URL", "https://github.com"), os.environ.get("GITHUB_RUN_ID", "")
    said = (("report only: " if report and word else "") + (word or lines[0]) + _unreviewed(lines))[:140]
    where = f"{server}/{os.environ.get('GITHUB_REPOSITORY', repo)}/actions/runs/{run}"
    sha = pull["head"]["sha"]
    if (result or os.environ.get("SKYWRIGHTS_RESULT", "status")) == "check":
        check = {"name": JUDGE, "head_sha": sha, "details_url": where}
        check["output"] = {"title": said, "summary": review.hide("\n".join(lines))[:60000]}
        if word:
            check |= {"status": "completed", "conclusion": CONCLUSIONS["report" if report else word]}
        else:
            check["status"] = "in_progress"
        call(f"repos/{repo}/check-runs", check)
    else:
        state = "pending" if not word else "success" if report or word == PASS else "failure"
        call(
            f"repos/{repo}/statuses/{sha}",
            {"state": state, "context": "skywrights", "description": said, "target_url": where},
        )
    if not word:
        return
    # The comment belongs to the pull request, not to one commit. An answer about a commit that is no longer its head
    # stays on that commit's status only, so a slow old answer can't replace the newer one.
    head = call(f"repos/{repo}/pulls/{pull['number']}")["head"]["sha"]
    if head != sha:
        print(f"The pull request moved on to {head}, so the comment about {sha} isn't written.")
        return
    # An @name written by the change or the reviewer must not call anyone, and a `<!--` must not hide a line.
    text = re.sub("[@<]", "\\g<0>\u200b", review.hide("\n".join(lines)))
    mode = " (report only, nothing is blocked)" if report else ""
    body = {"body": f"{MARK}\n**Skywrights: {word}**{mode} for commit `{sha}`\n\n{text}"[:60000]}
    where = f"repos/{repo}/issues/{pull['number']}/comments"
    for comment in call(where + "?per_page=100"):
        if comment["user"]["login"] == "github-actions[bot]" and comment["body"].startswith(MARK):
            call(f"repos/{repo}/issues/comments/{comment['id']}", body, "PATCH")
            return
    call(where, body)


def main(folder="."):
    """Reads the event GitHub started this job with. Exit code 0 means the job did its work, whatever the answer was."""
    if os.environ.get("SKYWRIGHTS_PULL"):
        return judge(folder, os.environ["SKYWRIGHTS_REPO"], os.environ["SKYWRIGHTS_PULL"])
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as file:
        event = json.load(file)
    run, repo = event["workflow_run"], event["repository"]["full_name"]
    owner = (run.get("head_repository") or {}).get("owner", {}).get("login", "")
    asked = {"state": "open", "base": event["repository"]["default_branch"], "head": f"{owner}:{run['head_branch']}"}
    pulls = github(f"repos/{repo}/pulls?{urlencode(asked)}")
    pull = next((p for p in pulls if p["head"]["sha"] == run["head_sha"]), None)
    return _decide_one(folder, repo, pull)


def judge(folder, repo, number):
    """For a judge outside the repo: one pull request, named by its number. Only one into the main branch counts."""
    pull = github(f"repos/{repo}/pulls/{int(number)}")
    main = github(f"repos/{repo}")["default_branch"]
    if pull["state"] != "open" or pull["base"]["ref"] != main:
        print(f"Pull request {number} isn't open against {main}. Nothing to do.")
        return 0
    return _decide_one(folder, repo, pull)


def _decide_one(folder, repo, pull):
    if not pull:
        print("No open pull request to the main branch has this commit. Nothing to do.")
        return 0
    report = False
    try:
        git = Repo(folder)
        report, _ = mode(settings(git.show(git.main(), COMMANDS)))
        word, lines, report = decide(git, repo, pull)
    except Exception as problem:
        # Without an answer, a required status would wait forever.
        said = str(problem) if isinstance(problem, Problem) else type(problem).__name__ + ", see the log of this job"
        publish(repo, pull, NEEDS, [f"the check itself stopped: {said}"], report)
        raise
    publish(repo, pull, word, lines, report)
    print("\n".join(["Skywrights: " + (word or "waiting"), *lines]))
    if word == PASS and not report and merger(settings(git.show(git.main(), COMMANDS)))[0] == "agent":
        merge(git, repo, pull)
    return 0


def merge(git, repo, pull, call=github):
    """`Merge: agent`: after a pass in block mode, merge the commit that passed. Never a plan, never a draft, and only
    while that commit is still the head: GitHub refuses the merge if the head moved. A refused merge changes nothing."""
    sha, main = pull["head"]["sha"], git.main()
    plans = [path for _, path in git.changes(git.base(main, sha), sha) if path.startswith("skywrights/plans/")]
    if plans or pull.get("draft"):
        print("Not merged: " + ("it changes a plan, which only you merge" if plans else "it is a draft"))
        return False
    try:
        call(f"repos/{repo}/pulls/{pull['number']}/merge", {"sha": sha, "merge_method": "merge"}, "PUT")
    except Problem as problem:
        print(f"Not merged: {problem}")
        return False
    print(f"Merged {sha}, because `Merge: agent` and it passed.")
    return True
