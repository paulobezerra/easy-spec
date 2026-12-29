# Proofs: EAS-002

R1, R2 and R3 ran in this session on new temporary projects (`ARTIFACT_LANGUAGE=en`), with the repository's tool, following the `SKILL.md` of this repository. They were run by the agent that implemented the spec and wrote the projects, not by an independent agent. Before the change there was no skill to run.

- C01: tests/test_es.py - Verify.test_branch_scope_is_what_changed_and_base_is_the_whole_project, Verify.test_uncovered_files_without_git
- C02: tests/test_es.py - Verify.test_documented_specs_from_newest_to_oldest, Verify.test_doc_creates_and_adds_to_the_lines, Verify.test_bad_lines_and_removed_files_stop_check_and_commit
- C03: tests/test_es.py - Verify.test_one_spec_with_its_proofs_files_and_documents, Verify.test_files_on_the_base_and_none_at_all, Verify.test_proof_forms_by_type
- C04: tests/test_es.py - Verify.test_next_step_after_each_commit
- C05: R1 -> reported with file, line, case and `es-code SPC-001`: cap missing (`fees.py:6`, [80, 80] gives 160; C02 cites a test that does not check it), C03 PENDING, C04 proven by command, C05 test compares 2 days -> 10, and `shipping.py:2` (total 120 charged 10, documented as free); C01 not reported, no style remark; `notify` mentioned apart, `telemetry.py` not mentioned; only `docs/` changed and nothing of the project ran
- C06: R1 -> `docs/coupons.md` created by `doc` for SPC-002; `docs/cart.md` updated and given SPC-003; no document for SPC-001; `docs/shipping.md` unchanged; `docs/receipt.md` not opened; commit `docs: document coupons and bulk discount` holds those two files only
- C07: R2 -> `VERIFY_DOCS=no`: SPC-002 (15 minutes) wins, no problem reported, no `docs/`, HEAD 2958674 before and after. `yes`: `docs/export.md` created by `doc` with `Files:` and no `Specs:` (test and `settings.json` in it, no document of their own), its code not reported as unasked; `docs/session-timeout.md` for both specs; commit `docs: ...` holds the two documents only
- C08: R3 -> es-verify before the commit found `CAP = 1000` (planted after the tests passed); fixed, only the C02 test run again, es-verify not run again; commit 14effdc holds `fees.py`, its test, `proofs.md` and `docs/late-fees.md`. The instruction to write the blocked document after the fix was added to the texts during this run
- C09: command yaml parse of the frontmatter of `skills/es-verify/SKILL.md`, `ls -A skills/es-verify` and `grep -n "es-verify" .es/project.md` -> `name: es-verify`, non-empty description covering verify and document; only `SKILL.md`; line 7, the layout line
- C10: command `python3 skills/es-init/scripts/es.py config` -> VERIFY_ON_COMMIT=yes (before: no)
