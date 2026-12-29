# Proofs: SPC-002

R1 and R2 ran in one session on a temporary project (`ARTIFACT_LANGUAGE=en`), sources in Portuguese fixed before the first run, following `skills/es-backlog/SKILL.md`. Before the change there was no skill to run.

- C01: command yaml parse of the frontmatter -> `name: es-backlog`, non-empty description covering items and status; `ls -A skills/es-backlog` -> only `SKILL.md`; `python3 -m unittest discover -s tests` -> 62 tests, OK; `git diff --stat main -- skills/es-init skills/es-spec skills/es-code tests` -> empty (before: no skill folder)
- C02: R1 -> `payments.md` and `catalog.md` created by `new backlog`; PAY-7 kept as written; `id` gave PAY-008 and CAT-001, counted up skipping 009 (used by source PAY-9) to PAY-015 and CAT-003; no repeated ID in `backlog`
- C03: R1 source compared statement by statement -> 11 items with no acceptance criteria or tasks, the PAY-7 criterion and task kept as rules, coupon field and discount one item, refund dependency by ID; left-out list in the final message: 30 days, USD, 20 MB, meeting and coffee, document structure, each with its reason; no statement without a source, user or project origin
- C04: R1 -> Pix is one item, PAY-7 in the heading and PAY-9 in the text, not asked, merge reported
- C05: R1 -> PAY-012 written as "The checkout is bad." with `Missing:`, not asked
- C06: R1 -> one AskUserQuestion call before writing, three questions with options (refund deadline, stock notice vs wishlist, currency over several items); photo size not asked (project fixes 5 MB); items follow the answers (7 days, separate, BRL)
- C07: R2 -> PAY-016 added, PAY-7 expiry 30 to 15 minutes, no question; `git diff` shows that one changed line and the new item only, hand-written line untouched
- C08: R2 status request -> the 12 lines printed by `backlog`, `git status --short` empty, HEAD 962e527 before and after
- C09: R1, R2 -> `check` Structure OK on each file written; items in English; commits "docs: add payments and catalog backlog" (two backlog files) and "docs: update payments backlog" (one); final messages named `es-spec PAY-7` and `es-spec PAY-016`
- C10: command `grep -n "es-backlog" .es/project.md` -> line 7, the layout line (before: no match); `check .es/project.md` -> Structure OK
