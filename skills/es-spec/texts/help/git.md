## git
`git: user`: do not change git. `branch` and `commit` do nothing and say so.
`git: agent`: every change to git goes through this tool:
- `es.py branch <ID>`: es-spec adds `--type` and `--title` to create it; es-code only switches.
- `es.py commit --type <Conventional Commits type> --id <ID> --message "<what changed>" <files>`: name every file you created, changed or deleted in this step, and nothing else.
You may read with git (status, diff, log). Never run a git command that changes anything (add, commit, switch, checkout, stash, reset, restore, push, merge, rebase). If the tool reports that git or a hook refused, stop and tell the user.
