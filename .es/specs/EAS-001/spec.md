# EAS-001 — Fewer proofs and titled spec folders

## Objective
Specs get fewer acceptance criteria, each proving something that would do damage if it broke, and the folder of a new spec carries its title, as the branch does: `.es/specs/<ID>-<title>/`.

## Context
Backlog item `EAS-001` in `.es/backlog/easy-spec.md`. SPC-001 was born with 19 criteria and SPC-002 with 18; both were cut by hand.

User decisions:
- Prove what would do damage if it broke, with the smallest number of runs. A criterion that repeats another, or that the project checks already cover, does not go in.
- Old ID-only folders (`.es/specs/<ID>/`) are still read and are not renamed, here or in other projects: history stays as it is. Only new specs get the title. This replaces the backlog item's "The current folders are renamed".
- Calls still receive only the ID. Similar IDs are not mistaken for one another.
- The "fewer proofs" part is proven by a text check only: no `evals/` or `benchmarks/`, no trial run of es-spec.

The `<title>` part is the one the branch already uses (`make_branch`: `slug`, at most six words and 40 characters), so folder and branch end in the same name. A requirement that gets no criterion stays written in Context, as SPC-002 did ("Also required ..., with no proof run"), so that nothing the user asked is lost.

Files (`python3 -m unittest discover -s tests`: 62 tests pass today):
- `skills/es-init/scripts/es.py`: the folder name is taken as the ID in `spec_dir`, `spec_path`, `used_ids`, `item_status`, `with_spec`, `find_branch`, `require_spec`, `new_spec`, `start`, `check`, `check_before_commit` and in the "Next step" of `make_commit`. The spec's title line `# <ID> — <title>` says whose folder it is; `named_branches` matches `<ID>-<anything>`, so an ID `FUN` also matches a branch of `FUN-1`. Errors follow `Fail`.
- `tests/test_es.py`: tool tests; its helpers write ID-only folders, which keep covering the old layout.
- `skills/es-init/texts/spec/base.md`: the criteria rules es-spec receives for every type.
- `skills/es-init/texts/spec/improvement.md`, `bug.md`, `new.md`, `refactor.md`, `no-code.md`, `general.md`: each says which criteria to write; they must not ask for what the new rule leaves out.
- `skills/es-spec/SKILL.md`, `skills/es-code/SKILL.md`: their `commit` examples show the ID-only folder (`.es/specs/SPC-001/`), and the skills say to copy the calls. The examples take the new layout, and the text says the path is the one the tool printed (`new spec` prints the spec file, `start` the proof record), never one the agent builds.
- `benchmarks/docker/cell.py`: `specs()` takes the folder name as the ID and passes it to `es-code`.
- `evals/*/checks.py` read `.es/specs/*/`, which matches both layouts: unchanged.

## Acceptance criteria
- C01 [unit] `new spec --id SPC-001 --title "Short links"`, with `GIT=agent` and with `GIT=user`; then a title with no letters or digits -> the file is `.es/specs/SPC-001-short-links/spec.md` (branch `feature/SPC-001-short-links` with `GIT=agent`); the bad title exits 1 and creates neither file nor branch
- C02 [unit] `start`, `check`, `backlog` and `commit` given only the ID, for a titled folder and for an old ID-only folder, in the working tree and on another branch -> each finds the spec and its proofs; `commit` of a new spec ends with `Next step: es-code <ID>`, without the title
- C03 [unit] `id spc` and `new spec --id <ID>` when `<ID>` already has a spec, titled or old, here or on another branch -> `id` gives the next free number; `new spec` exits 1 and creates nothing, even with a different title
- C04 [unit] specs of `FUN-1`, `FUN-10` and `FUN-1-2`, then calls with each ID and with `FUN`, which has no spec -> each call reads only the spec and branch of its own ID; `FUN` finds none and can get its own spec
- C05 [command] `python3 skills/es-init/scripts/es.py spec new improvement bug refactor no-code general` -> the text says to prove only what would do damage if it broke, with the fewest runs; to leave out a criterion that repeats another or that the project checks cover; to keep a requirement without a criterion in Context; and no other line of the output demands a criterion against these; `grep -n "\.es/specs/" skills/es-spec/SKILL.md skills/es-code/SKILL.md` shows only titled paths (`.es/specs/SPC-001-<title>/`), and both files say to use the path the tool printed, never one built by the agent
- C06 [general] run `specs()` of `benchmarks/docker/cell.py` alone on a temporary workspace with titled specs, one in the working tree and one only on a branch (proof: a script that loads just that function, no benchmark run) -> it returns the two IDs, without titles

## Tasks
- T01 [improvement] (C01, C02, C03, C04): titled folders in the tool, with tests
- T02 [no-code] (C05): the fewer-proofs rule in the spec texts, and the path examples in the `SKILL.md` of es-spec and es-code
- T03 [no-code] (C06): IDs from titled folders in the benchmark cell

## Waves
1. T01, T02, T03
