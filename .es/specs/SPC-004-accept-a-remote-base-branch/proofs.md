# Proofs: SPC-004

- C01: tests/test_es.py - test_config_accepts_a_remote_base, test_config_refuses_and_writes_nothing
- C02: tests/test_es.py - test_a_remote_base_is_fetched_and_the_branch_starts_from_it
- C03: tests/test_es.py - test_a_failed_fetch_creates_nothing_and_user_git_does_not_fetch
- C04: tests/test_es.py - test_specs_only_on_the_remote_base_keep_their_ids
- C05: tests/test_es.py - test_a_branch_of_no_delivery_asks_where_to_start
- C06: tests/test_es.py - test_from_chooses_the_base_or_the_current_branch_only
- C07: tests/test_es.py - test_another_deliverys_branch_starts_from_the_base_without_asking
- C08: tests/test_es.py - test_a_remote_base_in_verify_and_its_local_branch_in_start
- C09: reading of step 2 of skills/es-init/SKILL.md -> who handles git is settled before the base; with GIT=agent the remote's default branch (origin/<name>) is taken without asking and the base is asked only when it cannot be detected; with GIT=user it is never asked; "(never origin/...)" is gone (before: "the local main branch (never origin/...)")
- C10: tests/test_es.py - test_start_finds_a_spec_that_only_the_remote_base_has
- C11: tests/test_es.py - test_a_remote_base_without_the_setup_uses_its_local_branch
