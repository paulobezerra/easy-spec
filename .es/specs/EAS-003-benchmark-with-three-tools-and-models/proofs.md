# Proofs: EAS-003

The dry-run tests need `BENCH_DRY=1` (Docker, no tokens).

- C01: tests/test_benchmarks.py - NineCells.test_cells_models_commands_and_order
- C02: tests/test_benchmarks.py - NineCells.test_verify_is_measured_apart
- C03: tests/test_benchmarks.py - OneScenario.test_step_that_delivers_nothing_gets_no_fixed_reply
- C04: tests/test_benchmarks.py - OneScenario.test_verify_is_cut_at_its_own_limit
- C05: tests/test_benchmarks.py - OneScenario.test_half_a_line_at_the_time_limit_is_recorded
- C06: tests/test_benchmarks.py - Transcript.test_incomplete_line_is_ignored
- C07: tests/test_benchmarks.py - OneScenario.test_no_tokens_in_the_first_scenario_stops_the_others
- C08: tests/test_benchmarks.py - OneScenario.test_plan_mode_has_its_two_stages
- C09: command: a script that runs `benchmarks/report.py` on a throwaway label and compares its competitor rows with the table of `../sdlc-lite` `2026-12-28.md` -> exit 0, 27/27 equal in both tables (before: no report.py, exit 1)
- C10: tests/test_benchmarks.py - Report.test_both_states_with_the_pairs_of_the_2026_12_28_report
- C11: tests/test_benchmarks.py - Report.test_missing_cell_and_missing_total_are_named_and_left_out
- C12: tests/test_benchmarks.py - Report.test_conditions_name_what_differs
- C13: tests/test_benchmarks.py - Profile.test_incomplete_line_is_ignored
- C14: tests/test_benchmarks.py - Profile.test_other_clis_are_named_as_not_read_and_show_no_numbers
- C15: tests/test_benchmarks.py - Report.test_partial_total_is_marked_and_left_out_of_the_token_pairs
