# Proofs: SPC-004

- C01: tests/test_es.py - test_config_accepts_a_remote_base, test_config_refuses_and_writes_nothing
- C02: tests/test_es.py - test_a_remote_base_is_fetched_and_the_branch_starts_from_it
- C03: tests/test_es.py - test_a_failed_fetch_creates_nothing_and_user_git_does_not_fetch
- C04: tests/test_es.py - test_specs_only_on_the_remote_base_keep_their_ids
- C07: tests/test_es.py - test_any_branch_starts_a_spec_from_the_base, test_a_missing_base_branch_is_said_to_be_missing
- C08: tests/test_es.py - test_a_remote_base_in_verify
- C09: reading of step 2 of skills/es-init/SKILL.md -> who handles git is settled before the base; with GIT=agent the remote's default branch (origin/<name>) is taken without asking and the base is asked only when it cannot be detected; with GIT=user it is never asked; "(never origin/...)" is gone (before: "the local main branch (never origin/...)")
- C10: tests/test_es.py - test_start_stops_on_a_spec_that_only_the_remote_base_has
