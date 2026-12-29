# EAS-004 — README, site and license

## Objective
Whoever finds the project, on GitHub or on its public page, learns what easy-spec is, how to install the set, how to go from a backlog to a verified delivery, and under which license they may use it.

## Context
Decided by the user:
- License: MIT.
- No benchmark numbers for now, and no benchmark is run. The README and the site are complete without a numbers section, with no "coming soon" notice and no earlier round cited. This replaces the numbers asked for in the backlog item. The section comes later, as a direct fix with the report, after the benchmark runs at the end of the backlog.

- easy-spec works in any coding agent that reads skills (`SKILL.md`) and runs commands in a terminal. No text says or suggests that only some agents are supported: the agents the benchmark measures are not a compatibility list.
- The install command is one, without `--agent`: `npx skills add paulobezerra/easy-spec --skill '*'`. One line says what the installer does without it; `--agent <name>` is given as the option to pick the agent directly, with the link to the installer's list of agents.
- How a skill is called depends on the agent: in general `/es-spec`; in some, such as Codex, `$es-spec`.
- They say when to use each way of working: a small delivery runs es-spec and es-code in the same session; a large one, in separate sessions.
- Git: the user chooses whether the agent handles it. In a project with a protected default branch, `es-verify all` on a new branch, created from the up-to-date default branch, takes the documentation in by pull request.
- The four values, in a few lines: first whether it is right (efficient, effective), then what it costs (agile, economical).
- The text is short: a reader understands what it is and installs it in under a minute, and the detail comes later. No result the project has not measured is promised.

The public page is `site/index.html`, published by GitHub Actions at `https://paulobezerra.github.io/easy-spec/`. Its visual reference is `../sdlc-lite/docs/index.html` (colors, highlighted top, cards, width, copy button), without its amount of text: one self-contained page in English. The example is the most important part of the page. The README links to the page and the page links to the repository.

Files:
- `README.md` (change): today it has only the description and the install command.
- `LICENSE` (new): the MIT text with `Copyright (c) 2026 Paulo Bezerra`, as in `../sdlc-lite/LICENSE`.
- `site/index.html` (new).
- `.github/workflows/pages.yml` (new): the project has no workflow yet.
- `skills/*/SKILL.md`, `skills/es-init/scripts/es.py` (read): source of every name, call and behavior the texts mention. The flow is es-init, es-backlog (optional), es-spec, es-code, es-verify; es-verify also takes a spec ID or `all`.
- `skills/es-init/texts/spec/base.md`, `texts/verify/base.md` (read): the four values. `docs/es-init.md` and `docs/es-verify.md` (read): the `GIT` option and `es-verify all`.
- `docs/es-init.md` (change): its installation says the same. The rest of `docs/` is left to es-verify.

Facts the texts rely on:
- With `GIT=agent` the tool creates branches and commits, and never pushes or opens a pull request; with `GIT=user` it touches nothing in git.
- `es-verify all` creates and switches no branch, so the user creates the new one. It writes documents only with `VERIFY_DOCS=yes`.

Checked on 2026-12-29:
- `npx skills add paulobezerra/easy-spec --skill '*'` works (the user's word); in a terminal it asks for agents, scope, method and confirmation.
- The repository is public and has no GitHub Pages site. Latest releases of the Pages actions: `actions/checkout` v7, `actions/configure-pages` v6, `actions/upload-pages-artifact` v5, `actions/deploy-pages` v5.
- The project checks pass (117 tests).

Without a proof run:
- That each agent loads and runs the installed skills: the proofs cover the installation only.
- The publication itself: it happens only after the merge into `main`, and needs Settings → Pages → Source set to "GitHub Actions" in the repository, which the user does.
- The license shown by GitHub, also read from `main`.

## Acceptance criteria
- C01 [general] read `README.md` (proof: compare each name, call and claim with the skills, `es.py` and `docs/`) -> opens with what easy-spec is, that it works in any coding agent that reads skills and runs terminal commands, and one install command without `--agent`, which installs the five skills; one line on what the installer does without it; `--agent <name>` as the option to pick the agent, with the link to the installer's list; no text says or suggests that only some agents are supported; after them, in short: es-init, es-backlog as optional, es-spec, es-code and es-verify in that order, each with what the user calls (in general `/`; in some agents, such as Codex, `$`) and gets; small delivery: es-spec and es-code in the same session, large: in separate sessions; the user chooses whether the agent handles git; protected default branch: `es-verify all` on a new branch from the up-to-date default, documentation by pull request; the four values, right (efficient, effective) before cost (agile, economical); every name and call exists; no result the project has not measured is promised; links to `https://paulobezerra.github.io/easy-spec/` and to `LICENSE` as MIT
- C02 [general] read `LICENSE` (proof: compare with the text of `gh api licenses/mit`) -> the MIT text, differing only in the filled line `Copyright (c) 2026 Paulo Bezerra`
- C03 [general] parse `site/index.html` with Python's `html.parser`, read its text and look at it in headless Chrome (proof: scripts run from the scratchpad, screenshots and comparison with the README) -> `lang="en"` and a title; a sticky top bar like the reference's, with the name, links to the sections and the repository, and a theme button; then, in this order: a short sentence saying what easy-spec is, a support line and the install command with a copy button, with the agents, installer line and `--agent` option of C01; an example, said to be one, with the request, the spec with two or three criteria and their proofs side by side, in the tool's format; the five steps as linked cards, es-backlog marked optional, each with its call and a sentence; what it does not do: no approval step, never pushes or opens a pull request, touches git only if allowed; the four values in four cards, right before cost; when to use one session or two, and the protected default branch; MIT license and repository. Light and dark follow the system until the theme button is used, no horizontal scroll on a phone, readable contrast, one file with no external dependency; no unmeasured result
- C04 [general] search `README.md` and `site/index.html` (proof: case-insensitive search for "benchmark", "coming soon" and token or time figures) -> no benchmark number, section, notice or earlier round
- C05 [general] load `.github/workflows/pages.yml` (proof: PyYAML script) -> runs on push to `main` and on manual dispatch; grants `contents: read`, `pages: write` and `id-token: write`; uploads `site` as the Pages artifact and deploys it with `actions/deploy-pages`

## Tasks
- T01 [no-code] (C01, C02, C04): write the README and add the MIT license
- T02 [new] (C03, C04): write the public page
- T03 [no-code] (C05): add the workflow that publishes `site/` to GitHub Pages

## Waves
1. T01, T02, T03
