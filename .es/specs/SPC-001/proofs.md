# Proofs: SPC-001

- C01: tests/test_es.py - Config.test_config_creates_the_five_lines_in_order
- C02: tests/test_es.py - Config.test_config_changes_one_line_and_shows_the_values
- C03: tests/test_es.py - Config.test_config_refuses_and_writes_nothing
- C04: tests/test_es.py - Config.test_check_names_file_line_and_fix_of_each_problem
- C05: tests/test_es.py - Git.test_missing_config_points_to_es_init
- C06: tests/test_es.py - Git.test_invalid_config_stops_every_step
- C07: tests/test_es.py - Config.test_steps_that_write_give_the_values
- C08: tests/test_es.py - Git.test_branch_starts_from_the_configured_base, Git.test_base_without_the_config_is_not_used, Git.test_user_git_is_never_touched_and_calls_still_work
- C09: tests/test_es.py - Config.test_project_needs_only_its_four_sections
- C10: command `grep -rniE "git: (agent|user)|verify-on-commit|verify-docs|base-branch|## Settings|user's language" skills evals/*/project` -> no output, exit 1 (before: 40 lines)
- C11: one run in this session with the repository's tool, by the agent that implemented the spec (not an independent agent), in a new temporary project written in English, the request given in Portuguese and no language stated: es-init wrote `ARTIFACT_LANGUAGE=en` from the README, code and commit; every call of es-init, es-spec and es-code exited 0 without opening config.env; project.md, spec, proofs, branch `feature/SPC-001-remove-punctuation-from-slugs` and the four commit messages are in English. The three SKILL.md carry the config.env and `ARTIFACT_LANGUAGE` rules (before: no mention), and es-init's says it is versioned, holds no secret and goes in the commit
- C12: command `es.py check .es/config.env` and `check .es/project.md` -> exit 0 (before: exit 1, no config.env); `config` -> GIT=agent, BASE_BRANCH=main, VERIFY_ON_COMMIT=no, VERIFY_DOCS=yes, ARTIFACT_LANGUAGE=en; `grep -niE "language|english" .es/project.md` -> no output
- C13: command the same `check` calls in the 5 `evals/*/project` -> exit 0 in all (before: no config.env); git user in 4 and agent in code-hidden-gap, BASE_BRANCH=main, both verify values no, ARTIFACT_LANGUAGE=en, as each project.md had
- C14: tests/test_es.py - Config.test_new_project_needs_a_valid_config
