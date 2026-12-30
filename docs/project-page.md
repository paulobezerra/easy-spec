# README, public page and license

Specs: EAS-004
Files: README.md, LICENSE, site/index.html, .github/workflows/pages.yml

## Purpose
For whoever finds easy-spec: the README on GitHub and the public page say what it is, how to install it, how to go from a backlog to a delivery and under which license it may be used.

## Behavior

### README and page
`README.md` and `site/index.html` are in English and agree on: what easy-spec is, that it works in any coding agent that reads skills and runs terminal commands, the single install command (see `es-init.md`), the flow (`es-backlog` and `es-verify` marked as optional), when to use one session or several, who handles Git and the four values. A change to one of them is made in the other too.

No text presents a list of supported agents: the agents the benchmark measures (see `benchmarks.md`) are not a compatibility list.

The page adds an example (request, spec and proofs, said to be one) and what easy-spec does not do. A fixed top bar links to the sections and the repository; its button switches the theme, which otherwise follows the system. The page is a single self-contained file. The README links to it and to `LICENSE`; the page links to the repository.

Neither shows benchmark numbers. No result the project has not measured is promised.

### Publication
`.github/workflows/pages.yml` publishes `site/` to GitHub Pages, at `https://paulobezerra.github.io/easy-spec/`, on every push to `main` and on manual dispatch.

The repository needs Settings → Pages → Source set to "GitHub Actions".

### License
MIT, in `LICENSE`.
