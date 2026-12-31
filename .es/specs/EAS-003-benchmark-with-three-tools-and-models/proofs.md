# Proofs: EAS-003

The dry-run tests need `BENCH_DRY=1` (Docker, no tokens).

- C01: tests/test_benchmarks.py - Cells.test_nine_cells_by_default_from_the_cheapest_scenario, Calls.test_model_of_each_cli, Calls.test_each_step_takes_the_full_permission_and_the_plan_step_the_plan_one, tests/test_agentcli.py - Commands.test_benchmark
- C02: tests/test_benchmarks.py - States.test_es_verify_is_counted_apart
- C03: tests/test_benchmarks.py - Stages.test_easy_spec_step_that_delivers_nothing_gets_no_fixed_reply
- C04: tests/test_benchmarks.py - Stages.test_es_verify_is_cut_at_its_own_limit
- C05: tests/test_agentcli.py - Readers.test_a_line_cut_in_half_is_ignored
- C06: tests/test_agentcli.py - Readers.test_a_line_cut_in_half_is_ignored
- C07: tests/test_benchmarks.py - Cells.test_no_tokens_in_the_first_scenario_stops_the_others
- C08: tests/test_benchmarks.py - Calls.test_prompts_of_plan_mode
- C09: command: a script that runs `benchmarks/report.py` on a throwaway label and compares its competitor rows with the table of `../sdlc-lite` `2026-12-28.md` -> exit 0, 27/27 equal in both tables (before: no report.py, exit 1)
- C10: tests/test_benchmarks.py - Report.test_both_states_with_the_pairs_of_the_2026_12_28_report
- C11: tests/test_benchmarks.py - Report.test_missing_cell_and_missing_total_are_named_and_left_out
- C12: tests/test_benchmarks.py - Report.test_conditions_name_what_differs
- C13: tests/test_benchmarks.py - Profile.test_incomplete_line_is_ignored
- C14: tests/test_benchmarks.py - Profile.test_other_clis_are_named_as_not_read_and_show_no_numbers
- C15: tests/test_benchmarks.py - Report.test_partial_total_is_marked_and_left_out_of_the_token_pairs
