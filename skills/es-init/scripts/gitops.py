"""What the tool does with git."""

import re
import subprocess
import sys

from common import Fail, call, folder_name, short_title
from configuration import CONFIG, required_config


# Conventional Branch prefixes (refactor/ is a common extension); any other spec type is a feature.
BRANCH_PREFIX = {"new": "feature", "improvement": "feature", "general": "feature",
                 "bug": "bugfix", "no-code": "chore", "refactor": "refactor"}


def git(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise Fail("git is not installed.", "Install git, or hand git to the user with: config GIT=user")


def local_branches(root):
    result = git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    return result.stdout.split() if result.returncode == 0 else []


def full_ref(branch):
    return branch if branch.startswith("refs/") else f"refs/heads/{branch}"


def remotes(root):
    return git(root, "remote").stdout.split()


def remote_of(root, base):
    """The remote of a base such as origin/main, or None when the base is a local branch."""
    if base in local_branches(root):
        return None
    return max((r for r in remotes(root) if base.startswith(r + "/")), key=len, default=None)


def base_ref(root, base):
    return f"refs/remotes/{base}" if remote_of(root, base) else f"refs/heads/{base}"


def local_base(root, base):
    """The local branch that counts as the base: main for origin/main."""
    remote = remote_of(root, base)
    return base[len(remote) + 1:] if remote else base


def base_refs(root):
    """The refs that can hold specs: the local branches and, when it is remote, the base."""
    base = required_config(root)["BASE_BRANCH"]
    return local_branches(root) + ([base_ref(root, base)] if remote_of(root, base) else [])


def fetch(root):
    """Update what is known of the remote before a branch is created; a failure stops the call."""
    if not remotes(root):
        return
    remote = remote_of(root, required_config(root)["BASE_BRANCH"])
    result = git(root, "fetch", *([remote] if remote else []))
    if result.returncode != 0:
        raise Fail("git fetch failed: " + refused(result), "Nothing was created. Tell the user.")


def in_ref(root, ref, path):
    return git(root, "cat-file", "-e", f"{ref}:./{path}").returncode == 0


def refused(result):
    return (result.stderr.strip() + "\n" + result.stdout.strip()).strip()


def switch(root, *args):
    result = git(root, "switch", *args)
    if result.returncode != 0:
        raise Fail("git refused: " + refused(result), "Nothing was changed. Tell the user.")


def make_branch(root, item_id, kind, title):
    """Create the delivery branch of a new spec from the configured base."""
    base = required_config(root)["BASE_BRANCH"]
    head = base_ref(root, base)
    if git(root, "rev-parse", "--verify", "-q", head).returncode != 0:
        raise Fail(f"The base branch '{base}' does not exist.",
                   "Nothing was created. Tell the user: create it, or set the right one: "
                   f"python3 {sys.argv[0]} config BASE_BRANCH=<name>")
    needed = (".es/project.md", CONFIG)
    if not all(in_ref(root, head, f) for f in needed):
        both = " and ".join(needed)
        raise Fail(f"The base branch '{base}' does not have {both} committed.",
                   f"Nothing was created. Tell the user: {base} needs them before a spec can start from it.")
    name = f"{BRANCH_PREFIX[kind]}/{folder_name(item_id)}-{short_title(title)}"
    switch(root, "--no-track", "-c", name, head)
    return {"branch": name, "message": f"Created {name} from {base}."}


def carries(subject, item_id):
    """Whether a commit subject names this whole ID: FUN-1 is in neither FUN-10 nor FUN-1-2."""
    names = {re.escape(item_id), re.escape(folder_name(item_id))}
    return bool(re.search(rf"(?<![A-Za-z0-9_])(?:{'|'.join(names)})(?![A-Za-z0-9_]|[-.][A-Za-z0-9])", subject))


def paths_of(result):
    return {line for line in result.stdout.splitlines() if line}


def history(root, *args):
    """[(time, subject, files)] of the commits, newest first; paths are relative to the project."""
    result = git(root, "-c", "core.quotepath=off", "log", "--no-renames", "--relative", "--name-only",
                 "--format=%x01%ct%x01%s", *args)
    commits = []
    for line in result.stdout.split("\n"):
        if line.startswith("\x01"):
            _, time, subject = line.split("\x01", 2)
            commits.append((int(time), subject, []))
        elif line and commits:
            commits[-1][2].append(line)
    return commits


def uncommitted(root):
    tracked = git(root, "-c", "core.quotepath=off", "diff", "--name-only", "--no-renames", "--relative", "HEAD")
    others = git(root, "-c", "core.quotepath=off", "ls-files", "--others", "--exclude-standard")
    return paths_of(tracked) | paths_of(others)


def changed_from(root, base):
    """What the current branch changed: committed since it left the base, uncommitted and untracked."""
    ref = base_ref(root, base)
    if git(root, "rev-parse", "--verify", "-q", ref).returncode != 0:
        raise Fail(f"The base branch '{base}' does not exist.",
                   f"Create it, or set the right one: python3 {sys.argv[0]} config BASE_BRANCH=<name>")
    fork = git(root, "merge-base", ref, "HEAD").stdout.strip()
    if not fork:
        raise Fail(f"This branch has no commit in common with '{base}'.", "Verify one spec: " + call("verify"))
    diff = git(root, "-c", "core.quotepath=off", "diff", "--name-only", "--no-renames", "--relative", fork)
    return paths_of(diff) | uncommitted(root)
