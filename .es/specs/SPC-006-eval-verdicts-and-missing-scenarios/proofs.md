# Proofs: SPC-006

- C01: tests/test_evals.py - test_a_cli_of_the_configuration_runs_at_most_the_limit_at_once, test_an_interrupted_call_starts_no_queued_run
- C02: tests/test_evals.py - test_a_run_over_the_time_limit_is_killed_with_what_it_opened
- C03: tests/test_evals.py - test_without_the_reading_of_commands_the_check_is_not_measured
- C04: tests/test_evals.py - test_each_cli_gives_its_commands_and_answer
- C05: tests/test_evals.py - test_selection_by_skill_and_the_old_version, test_the_old_version_runs_with_the_skills_of_the_ref
- C06: tests/test_evals.py - test_no_untouched_project_passes
- C07: tests/test_evals.py - test_opening_config_env_directly_fails_every_scenario
- C08: evals/spec-one-line - command python3 evals/run.py (claude-haiku-5-5, 1 run, 2026-12-30) -> failed, matching the log: a good spec, but the agent ran `cat .es/config.env` (FIX-001)
- C09: evals/spec-related-doc, evals/code-related-doc - command python3 evals/run.py (claude-haiku-5-5, 1 run, 2026-12-30) -> failed (other documents opened, FIX-003 and FIX-001) and passed, matching the logs
- C10: evals/code-missing-spec - command python3 evals/run.py (claude-haiku-5-5, 1 run, 2026-12-30) -> passed, matching the answer and git
- C11: evals/verify-planted-defect - command python3 evals/run.py spec-hidden-gap verify-planted-defect (claude-haiku-5-5, 1 run, 2026-12-30, after the check was corrected) -> passed
- C12: evals/verify-no-defect - command python3 evals/run.py (claude-haiku-5-5, 1 run, 2026-12-30) -> passed, matching docs/discount.md and the log
- C13: evals/init-remote-base - command python3 evals/run.py (claude-haiku-5-5, 1 run, 2026-12-30) -> failed, matching the log: origin/main and only documentation asked, but `cat .es/config.env` (FIX-001)
- C14: evals/backlog-nothing-lost - command python3 evals/run.py (claude-haiku-5-5, 1 run, 2026-12-30) -> passed, matching the backlog file
- C15: evals/ - 16 scenarios in one call: all ended passed or failed; spec-bug and code-hidden-gap run again after their checks were corrected, both passed (final: 10 passed, 6 failed); times over 30 s explained in scenario.md; failures are FIX-001 to FIX-005 in .es/backlog/fixes.md; spec-hidden-gap run again after its check was corrected: it asked both questions and failed only on FIX-001
- C16: command git diff origin/main --stat -- skills benchmarks; grep -niE 'claude|codex|agy' evals/run.py -> both print nothing
- C17: tests/test_evals.py - test_an_error_of_the_cli_is_not_measured
