# Proofs: EAS-002

R1 and R2 ran in this session on new temporary projects (`ARTIFACT_LANGUAGE=en`), with the repository's tool, following the `SKILL.md` of this repository. They were run by the agent that implemented the spec and wrote the projects, not by an independent agent. Before the change there was no skill to run. Verification before commits was dropped afterwards, and the verification text changed with it (the newest-wins rule among them); the runs were not repeated. Nor were they repeated after the document model was added (C16 to C19), so C05 to C07 show the skill before it. Nor after the `## Files` section replaced the `Files:` line (C20 to C22).

- C01: tests/test_es.py - Verify.test_branch_scope_is_what_changed_and_base_is_the_whole_project, Verify.test_uncovered_files_without_git
- C02: tests/test_es.py - Verify.test_documented_specs_from_newest_to_oldest, Verify.test_doc_creates_and_adds_to_the_lines, Verify.test_bad_lines_and_removed_files_stop_check_and_commit, Verify.test_doc_on_a_document_without_a_final_newline
- C03: tests/test_es.py - Verify.test_one_spec_with_its_proofs_files_and_documents, Verify.test_files_on_the_base_and_none_at_all, Verify.test_proof_forms_by_type, Verify.test_empty_proof_is_no_proof
- C04: tests/test_es.py - Verify.test_next_step_after_each_commit
- C05: R1 -> reported with file, line, case and `es-code SPC-001`: cap missing (`fees.py:6`, [80, 80] gives 160; C02 cites a test that does not check it), C03 PENDING, C04 proven by command, C05 test compares 2 days -> 10, and `shipping.py:2` (total 120 charged 10, documented as free); C01 not reported, no style remark; `notify` mentioned apart, `telemetry.py` not mentioned; only `docs/` changed and nothing of the project ran
- C06: R1 -> `docs/coupons.md` created by `doc` for SPC-002; `docs/cart.md` updated and given SPC-003; no document for SPC-001; `docs/shipping.md` unchanged; `docs/receipt.md` not opened; commit `docs: document coupons and bulk discount` holds those two files only
- C07: R2 -> `VERIFY_DOCS=no`: SPC-002 (15 minutes) wins, no problem reported, no `docs/`, HEAD 2958674 before and after. `yes`: `docs/export.md` created by `doc` with `Files:` and no `Specs:` (test and `settings.json` in it, no document of their own), its code not reported as unasked; `docs/session-timeout.md` for both specs; commit `docs: ...` holds the two documents only
- C09: command yaml parse of the frontmatter of `skills/es-verify/SKILL.md`, `ls -A skills/es-verify` and `grep -n "es-verify" .es/project.md` -> `name: es-verify`, non-empty description covering verify and document; only `SKILL.md`; line 7, the layout line
- C11: tests/test_es.py - Verify.test_commit_refuses_a_cited_test_that_is_not_in_the_file
- C12: tests/test_es.py - Config.test_config_creates_the_five_lines_in_order
- C13: command `grep -rnE "VERIFY_ON_COMMIT|CHECK_HOOK" skills tests .es/config.env .es/project.md evals/*/project` -> no output, exit 1 (before: 17 lines)
- C14: command `git diff main -- skills/es-code skills/es-init/texts/code` -> no output: the removal of the sentence on the dropped key is already in `main` and nothing else differs
- C15: command `grep -n "newest wins" skills/es-init/texts/verify/base.md` -> one line, the rule for specs with no document with `VERIFY_DOCS` `yes` or `no` (before: under `VERIFY_DOCS=no` only)
- C16: tests/test_es.py - Verify.test_doc_creates_the_model_unless_docs_has_its_own_format
- C17: tests/test_es.py - Verify.test_check_and_commit_validate_purpose_and_behavior
- C18: PENDING, `Structure OK: docs/es-verify.md` and 0, but 980 words, over the 810 of the text before the original change; it had 931 before the `## Files` change, grown by later specs
- C19: read `texts/verify/base.md` -> under `## Text of a document`, one line each for: only what is needed to use or change; from the code, not the spec; one document per behavior; update only what differs; unhandled failure is a problem; no password, key or real personal data. Under `## Document`, the model and the exception for a format of the project (before: none of these)
- C20: tests/test_es.py - Verify.test_doc_alone_converts_the_former_line_into_the_files_section, Verify.test_the_files_section_is_read_like_the_former_line, Verify.test_doc_does_not_add_the_section_inside_an_unclosed_block
- C21: tests/test_es.py - Verify.test_es_spec_and_es_code_read_the_files_section
- C22: command `grep -c "^Files:" docs/*.md; grep -c "^## Files$" docs/*.md` -> 0 and 1 for each of the 8 documents, each converted with `python3 skills/es-init/scripts/es.py doc <document>`; compared with HEAD, the lines with text and the listed files are the same (before: 1 and 0)
