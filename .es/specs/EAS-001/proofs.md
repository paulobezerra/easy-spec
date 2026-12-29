# Proofs: EAS-001

- C01: tests/test_es.py - TitledFolders.test_new_spec_folder_carries_the_title
- C02: tests/test_es.py - TitledFolders.test_calls_find_titled_and_old_folders_by_id, test_committing_a_new_spec_names_only_the_id
- C03: tests/test_es.py - TitledFolders.test_used_ids_are_seen_in_titled_and_old_folders
- C04: tests/test_es.py - TitledFolders.test_similar_ids_are_not_mistaken
- C05: command `python3 skills/es-init/scripts/es.py spec new improvement bug refactor no-code general` -> says to prove only what would do damage if it broke, with the fewest runs, to leave out repeated or check-covered criteria and to keep an unproven requirement in Context; the type texts read and reworded where they demanded more (before: no such rule). command `grep -n "\.es/specs/" skills/es-spec/SKILL.md skills/es-code/SKILL.md` -> 2 lines, both `.es/specs/SPC-001-<title>/` (before: `.es/specs/SPC-001/`); both files say to use the printed path, never a built one
- C06: script loading only `specs()` from benchmarks/docker/cell.py, on a workspace with one titled spec in the working tree and one only on a branch -> ['SPC-001', 'SPC-002'] (before: ['SPC-001-short-links', 'SPC-002-short-links'])
