# EAS-004 — README, site and license

## Objective
Whoever finds the project, on GitHub or on its public page, learns what easy-spec is, how to install the set, how to go from a backlog to a verified delivery, and under which license they may use it.

## Context
Decided by the user:
- License: MIT.
- No benchmark numbers for now, and no benchmark is run. The README and the site are complete without a numbers section, with no "coming soon" notice and no earlier round cited. This replaces the numbers asked for in the backlog item. The section comes later, as a direct fix with the report, after the benchmark runs at the end of the backlog.

The public page is `site/index.html`, published by GitHub Actions at `https://paulobezerra.github.io/easy-spec/`. Its example is `../sdlc-lite/docs/index.html`: one self-contained page in English. The README links to the page and the page links to the repository.

Files:
- `README.md` (change): today it has only the description and the install command.
- `LICENSE` (new): the MIT text with `Copyright (c) 2026 Paulo Bezerra`, as in `../sdlc-lite/LICENSE`.
- `site/index.html` (new).
- `.github/workflows/pages.yml` (new): the project has no workflow yet.
- `skills/*/SKILL.md`, `skills/es-init/scripts/es.py` (read): source of every name, call and behavior the texts mention. The flow is es-init, es-backlog (optional), es-spec, es-code, es-verify; es-verify also takes a spec ID or `all`.
- `docs/` is left to es-verify.

Checked on 2026-12-29:
- `npx skills add paulobezerra/easy-spec --skill '*' --agent claude-code -y` in an empty folder installed es-backlog, es-code, es-init, es-spec and es-verify.
- The repository is public and has no GitHub Pages site. Latest releases of the Pages actions: `actions/checkout` v7, `actions/configure-pages` v6, `actions/upload-pages-artifact` v5, `actions/deploy-pages` v5.
- The project checks pass (117 tests).

Without a proof run:
- The publication itself: it happens only after the merge into `main`, and needs Settings → Pages → Source set to "GitHub Actions" in the repository, which the user does.
- The license shown by GitHub, also read from `main`.
- The look of the page: the project has no browser driver.

## Acceptance criteria
- C01 [general] read `README.md` (proof: compare each name and call with the skills and `es.py`, and run its install command in an empty folder) -> says what easy-spec is; its install command installs the five skills; presents es-init, es-backlog as optional, es-spec, es-code and es-verify in that order, each with what the user calls and gets; every name and call exists; links to `https://paulobezerra.github.io/easy-spec/` and to `LICENSE` as MIT
- C02 [general] read `LICENSE` (proof: compare with the text of `gh api licenses/mit`) -> the MIT text, differing only in the filled line `Copyright (c) 2026 Paulo Bezerra`
- C03 [general] parse `site/index.html` with Python's `html.parser` and read its text (proof: script run from the scratchpad) -> `lang="en"` and a title; says what easy-spec is, the same install command and the same flow as the README, the MIT license, and links to `https://github.com/paulobezerra/easy-spec`; every `#` link has its target; no file is referenced by a relative or root path that `site/` does not hold
- C04 [general] search `README.md` and `site/index.html` (proof: case-insensitive search for "benchmark", "coming soon" and token or time figures) -> no benchmark number, section, notice or earlier round
- C05 [general] load `.github/workflows/pages.yml` (proof: PyYAML script) -> runs on push to `main` and on manual dispatch; grants `contents: read`, `pages: write` and `id-token: write`; uploads `site` as the Pages artifact and deploys it with `actions/deploy-pages`

## Tasks
- T01 [no-code] (C01, C02, C04): write the README and add the MIT license
- T02 [new] (C03, C04): write the public page
- T03 [no-code] (C05): add the workflow that publishes `site/` to GitHub Pages

## Waves
1. T01, T02, T03
