"""Create Claude Code worktrees in `.worktrees/` under the main checkout.

Claude Code sends the hook input as JSON on stdin and reads the worktree path
from the last line of stdout. A nonzero exit cancels the creation.
"""

import json
from pathlib import Path
import subprocess
import sys

BASE = "origin/main"


def git(directory, *arguments, check=True):
    return subprocess.run(
        ["git", "-C", str(directory), *arguments],
        check=check, stdout=subprocess.PIPE, text=True,
    )


def worktrees(directory):
    """Map each registered worktree path to its branch, main checkout first."""
    branches = {}
    path = None
    for line in git(directory, "worktree", "list", "--porcelain").stdout.splitlines():
        if line.startswith("worktree "):
            path = Path(line.removeprefix("worktree "))
            branches[path] = None
        elif line.startswith("branch refs/heads/"):
            branches[path] = line.removeprefix("branch refs/heads/")
    return branches


def fetch(root):
    try:
        subprocess.run(
            ["git", "-C", str(root), "fetch", "--quiet", "origin", "main"],
            stdout=sys.stderr, timeout=20, check=True,
        )
    except (subprocess.SubprocessError, OSError) as error:
        print(f"Using the last fetched {BASE}: {error}", file=sys.stderr)


def main():
    event = json.load(sys.stdin)
    name = event["name"]
    if "claude" in name.lower():
        sys.exit(f"Worktree name {name!r} contains 'claude'. Use a descriptive name.")

    registered = worktrees(event["cwd"])
    root = next(iter(registered))
    target = root / ".worktrees" / name.replace("/", "-")

    if target in registered:
        if not target.is_dir():
            sys.exit(f"{target} is registered but missing. Run `git worktree prune`.")
        if registered[target] != name:
            sys.exit(f"{target} is on branch {registered[target]!r}, not {name!r}. Use another name.")
    else:
        branch = git(root, "show-ref", "--verify", "--quiet", f"refs/heads/{name}", check=False)
        if branch.returncode == 0:
            print(f"Using the existing branch {name!r} at its current commit.", file=sys.stderr)
            source = [str(target), name]
        else:
            fetch(root)
            source = ["--no-track", "-b", name, str(target), BASE]
        git(root, "worktree", "add", "--quiet", *source)

    print(target)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(f"Cannot create the worktree: git exited with status {error.returncode}.")
