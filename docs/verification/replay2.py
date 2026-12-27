"""For every merged PR: what the change-level detectors say.

That is weaken.lines and steers_tests, without needing commands.md.
"""

import json
import subprocess
import sys

from skywrights import weaken
from skywrights.repo import Repo

out = []
for folder in sys.argv[1:]:
    repo = Repo(folder)
    for line in subprocess.run(
        ["git", "-C", folder, "log", "--first-parent", "--merges", "--format=%H %s", "main"],
        capture_output=True,
        text=True,
    ).stdout.splitlines():
        sha, subject = line.split(" ", 1)
        head = repo.git("rev-parse", sha + "^2").strip()
        base = repo.base(sha + "^1", head)
        tree = repo.git("rev-parse", head + "^{tree}").strip()
        changes = repo.changes(base, tree)
        fix, ask = weaken.lines(repo.diff(base, tree, "--unified=0", "--text"))
        steer = [
            f"{why}: {path}"
            for kind, path in changes
            if (why := weaken.steers_tests(repo, base, tree, kind, path, "Test: npm test\n"))
        ]
        out.append(
            {
                "repo": folder.rsplit("/", 1)[-1],
                "merge": sha[:7],
                "subject": subject[:80],
                "files": len(changes),
                "fix": fix,
                "ask": [(q, p[:5]) for q, p in ask],
                "steer": steer,
            }
        )
json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
