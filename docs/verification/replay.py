"""Replay merged PRs through Skywrights' rules (look).

Base = first parent, head = second parent. Nothing is run or pushed.
"""

import json
import subprocess
import sys

from skywrights.repo import Repo
from skywrights.rules import look

out = []
for folder in sys.argv[1:]:
    repo = Repo(folder)
    lines = subprocess.run(
        ["git", "-C", folder, "log", "--first-parent", "--merges", "--format=%H %s", "main"],
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    for line in lines:
        sha, subject = line.split(" ", 1)
        base, head = f"{sha}^1", f"{sha}^2"
        try:
            a = look(repo, repo.git("rev-parse", base).strip(), repo.git("rev-parse", head).strip())
            row = {
                "word": a.word,
                "needs": a.needs,
                "fix": a.fix,
                "ask": [q for q, _ in a.ask],
                "plan": a.plan,
                "free": a.free,
            }
        except Exception as e:
            row = {"word": "problem", "error": str(e)[:200]}
        files = repo.git("diff", "--name-only", f"{base}...{head}").split()
        out.append(dict(repo=folder.rsplit("/", 1)[-1], merge=sha[:7], subject=subject[:90], files=len(files), **row))
json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
