# EAS-004 — README, site and license

## Objective
Whoever finds the project, on GitHub or on its public page, learns what easy-spec is, how to install the set, how to go from a backlog to a verified delivery, and under which license they may use it.

## Context
Decided by the user:
- License: MIT.
- No benchmark numbers for now, and no benchmark is run. The README and the site are complete without a numbers section, with no "coming soon" notice and no earlier round cited. This replaces the numbers asked for in the backlog item. The section comes later, as a direct fix with the report, after the benchmark runs at the end of the backlog.

- The README and the site install for Claude Code, Codex and Antigravity, each with its own command.
- They say when to use each way of working: a small delivery runs es-spec and es-code in the same session; a large one, in separate sessions.
- Git: the user chooses whether the agent handles it. In a project with a protected default branch, `es-verify all` on a new branch, created from the up-to-date default branch, takes the documentation in by pull request.
- The four values, in a few lines: first whether it is right (efficient, effective), then what it costs (agile, economical).
- The text is short: a reader understands what it is and installs it in under a minute, and the detail comes later. No result the project has not measured is promised.

The public page is `site/index.html`, published by GitHub Actions at `https://paulobezerra.github.io/easy-spec/`. Its example is `../sdlc-lite/docs/index.html`: one self-contained page in English. The README links to the page and the page links to the repository.

Files:
- `README.md` (change): today it has only the description and the install command.
- `LICENSE` (new): the MIT text with `Copyright (c) 2026 Paulo Bezerra`, as in `../sdlc-lite/LICENSE`.
- `site/index.html` (new).
- `.github/workflows/pages.yml` (new): the project has no workflow yet.
- `skills/*/SKILL.md`, `skills/es-init/scripts/es.py` (read): source of every name, call and behavior the texts mention. The flow is es-init, es-backlog (optional), es-spec, es-code, es-verify; es-verify also takes a spec ID or `all`.
- `skills/es-init/texts/spec/base.md`, `texts/verify/base.md` (read): the four values. `docs/es-init.md` and `docs/es-verify.md` (read): the `GIT` option and `es-verify all`.
- `docs/` is not changed here: it is left to es-verify.

Facts the texts rely on:
- Codex calls a skill with `$es-spec`; Claude Code and Antigravity, with `/es-spec`.
- With `GIT=agent` the tool creates branches and commits, and never pushes or opens a pull request; with `GIT=user` it touches nothing in git.
- `es-verify all` creates and switches no branch, so the user creates the new one. It writes documents only with `VERIFY_DOCS=yes`.

Checked on 2026-12-29:
- `npx skills add paulobezerra/easy-spec --skill '*' --agent <agent> -y`, each in an empty folder with an empty home, installed es-backlog, es-code, es-init, es-spec and es-verify: `claude-code` in `.claude/skills`; `codex` and `antigravity` in `.agents/skills`. `-y` only skips the prompts.
- The repository is public and has no GitHub Pages site. Latest releases of the Pages actions: `actions/checkout` v7, `actions/configure-pages` v6, `actions/upload-pages-artifact` v5, `actions/deploy-pages` v5.
- The project checks pass (117 tests).

Without a proof run:
- That Codex and Antigravity load and run the installed skills: the proofs cover the installation only.
- The publication itself: it happens only after the merge into `main`, and needs Settings → Pages → Source set to "GitHub Actions" in the repository, which the user does.
- The license shown by GitHub, also read from `main`.
- The look of the page: the project has no browser driver.

## Acceptance criteria
- C01 [general] read `README.md` (proof: compare each name, call and claim with the skills, `es.py` and `docs/`, and run each of its install commands in an empty folder with an empty home) -> opens with what easy-spec is and the install commands for Claude Code, Codex and Antigravity, each installing the five skills; after them, in short: es-init, es-backlog as optional, es-spec, es-code and es-verify in that order, each with what the user calls (`$` in Codex, `/` in the others) and gets; small delivery: es-spec and es-code in the same session, large: in separate sessions; the user chooses whether the agent handles git; protected default branch: `es-verify all` on a new branch from the up-to-date default, documentation by pull request; the four values, right (efficient, effective) before cost (agile, economical); every name and call exists; no result the project has not measured is promised; links to `https://paulobezerra.github.io/easy-spec/` and to `LICENSE` as MIT
- C02 [general] read `LICENSE` (proof: compare with the text of `gh api licenses/mit`) -> the MIT text, differing only in the filled line `Copyright (c) 2026 Paulo Bezerra`
- C03 [general] parse `site/index.html` with Python's `html.parser` and read its text (proof: script run from the scratchpad, and comparison with the README) -> `lang="en"` and a title; opens with what easy-spec is and the same three install commands; then the same flow, when to use, git, values and MIT license as C01, with no result the project has not measured; links to `https://github.com/paulobezerra/easy-spec`; every `#` link has its target; no file is referenced by a relative or root path that `site/` does not hold
- C04 [general] search `README.md` and `site/index.html` (proof: case-insensitive search for "benchmark", "coming soon" and token or time figures) -> no benchmark number, section, notice or earlier round
- C05 [general] load `.github/workflows/pages.yml` (proof: PyYAML script) -> runs on push to `main` and on manual dispatch; grants `contents: read`, `pages: write` and `id-token: write`; uploads `site` as the Pages artifact and deploys it with `actions/deploy-pages`

## Tasks
- T01 [no-code] (C01, C02, C04): write the README and add the MIT license
- T02 [new] (C03, C04): write the public page
- T03 [no-code] (C05): add the workflow that publishes `site/` to GitHub Pages

## Waves
1. T01, T02, T03
