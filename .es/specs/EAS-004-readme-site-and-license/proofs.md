# Proofs: EAS-004

- C01: command `grep -niE 'codex|antigravity|claude|npx skills add' README.md` -> one install command, without `--agent`; no list of agents, Codex only as the `$es-spec` example; README read against the criterion, the skills and `docs/es-init.md` -> it has every item (before: three commands, one per agent)
- C02: command `gh api licenses/mit --jq .body` with year and name filled, diffed with `LICENSE` -> the only difference is the empty last line added by `gh` output; the unfilled text differs also in `Copyright (c) 2026 Paulo Bezerra` (before: no LICENSE)
- C03: command html.parser script on `site/index.html` -> lang `en`, title "easy-spec: spec-driven development skills for coding agents", one install command equal to the README's, no broken `#` link, no local file reference, external links to the repository and to the installer's list of agents; text read beside the README -> same content (before: three install commands)
- C04: command `grep -niwE 'benchmarks?|coming soon|tokens?|rounds?|[0-9]+ ?(s|seconds|min|minutes)' README.md site/index.html` -> no match
- C05: command PyYAML script on `.github/workflows/pages.yml` -> push to `main` and `workflow_dispatch`; `contents: read`, `pages: write`, `id-token: write`; `actions/upload-pages-artifact@v5` with path `site`, then `actions/deploy-pages@v5` (before: no file)
