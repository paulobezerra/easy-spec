# SPC-003 — Use docs in es-spec and es-code

## Objective
Make `es-spec` and `es-code` use the documents in `docs/` as a shortcut to understand the project and find its code. Today only `es-verify` reads them.

## Context
- `skills/es-init/scripts/es.py`: change. `es-spec` begins with `spec <type>...` (`context()` and `run()`), `es-code` with `start <ID>` (`start()`). `read_document()` already gives a document's title (first `#` heading) and its `Files:` entries; `documents()` and `covers()` are the crossing `verify` uses: reuse them. `documents()` skips documents with neither line, which the `es-spec` list must still show. `project_entry()` tells whether a cited path is a file of the project.
- `skills/es-init/texts/`: change. The sentences printed with each list are ready-made texts, as the project practice asks; a new file under `texts/spec/` or `texts/code/` would become a type (`topics()`).
- `skills/es-spec/SKILL.md`, `skills/es-code/SKILL.md`: change only if what they say the opening call prints needs it.
- `tests/test_es.py`: change. `Base` builds throwaway projects; the `Verify` class already writes documents.
- A document is a file under `docs/`, subfolders included, with a suffix in `DOC_SUFFIXES`.
- The lists depend only on what is in `docs/`, not on `VERIFY_DOCS`, which is about writing documentation.
- Neither step checks a document against the code: that is `es-verify`'s work, which does not change.
- "Files cited in the spec" means paths from the project root anywhere in the spec, with or without backticks or a `:line` suffix. A bare file name such as `es.py` is not matched.
- No proof run, by the user's decision (no eval): that the agent opens only the related documents, in one command, starts from the files they list, and cites no document by hand in the spec; that in `es-code` it opens only the documents whose title relates to the spec, or none. Only the sentences that ask for it are proven.
- Observed today: `spec improvement` prints the rules, the proof types and `ARTIFACT_LANGUAGE`, with no mention of `docs/`, which holds 8 documents. The 117 tests pass.

## Acceptance criteria
- C01 [integration] `spec improvement` in a project with documents in `docs/` and in a subfolder of it -> after the text it prints today, one line per document, sorted by path, with the path, the title and the entries of its `Files:` line; a document with no title or no `Files:` line shows what it has; an unreadable one (not UTF-8) shows its path and the call succeeds
- C02 [integration] the list of C01 -> it comes with sentences telling the agent to pick by title the documents related to the request, open only those in one command, start from the files they list instead of searching the project, cite no document by hand in the spec and not check them against the code
- C03 [integration] `spec improvement` with no `docs/` folder, or one with no document -> the same output as today
- C04 [integration] `start <ID>` of a spec that cites a file a document lists, and another under a folder a document lists (`Files: src/`) -> the output names each of those documents once, with path and title, and no other document
- C05 [integration] the documents of C04 in the output of `start` -> it says to open, together with the spec's files, only those whose title relates to the spec, or none, as a shortcut to understand and find the code, without checking them against it
- C06 [integration] `start <ID>` with no document, or none covering a cited file -> nothing about documents is printed

## Tasks
- T01 [new] (C01, C02, C03): list the documents and their sentences at the end of `spec`, with tests
- T02 [new] (C04, C05, C06): cross the files cited in the spec with the documents' `Files:` in `start`, reusing the `verify` crossing, with tests

## Waves
1. T01
2. T02
