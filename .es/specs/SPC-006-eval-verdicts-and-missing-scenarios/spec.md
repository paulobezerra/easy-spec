# SPC-006 — Eval verdicts and missing scenarios

## Objective
`evals/run.py` gives passed or failed by itself, with any configured CLI, and every change delivered without an eval (SPC-001 to SPC-004, EAS-001, EAS-002, EAS-006) gets a short scenario.

## Context
User decisions:
- `run.py` uses only the Python standard library, no new dependency.
- All runs go in parallel, with a configurable limit of runs at a time (no limit unless set). Each one is announced when it ends, with its time. After 3 minutes the agent and the processes it opened are killed.
- Each CLI is an entry in a configuration file: the command, the cheap model and how to read the commands run from its log. No CLI is written in the code. Without that reading, a check that needs it is "not measured", never passed.
- This delivery configures claude (`claude-haiku-5-5`), codex (`gpt-6-luna`) and agy (`gemini-4-hydrogen-medium`). The scenarios are run with claude; those in which the agent must ask are also run with codex and agy.
- One command runs everything, or only the scenarios of one skill. The verdict comes from the scenario's `checks.py`, which looks at files, git, commands run and, by plain text search, the agent's final answer and the questions it asked. No model judges.
- Normally 1 run per scenario. When a text changes: 1 run with the old version, to see whether the scenario catches the error, and 3 with the new one. The scenarios of this spec prove what is already done: 1 run with the current version.
- Time target: each run under 30 s, new and current scenarios. When it cannot be, the smallest possible, with the reason in `scenario.md`. Get there with smaller projects, one behavior per scenario and no real waiting: a fake slow test only records that it ran. Missing the target never fails a scenario, and no shortcut may stop a scenario from catching its error.
- A scenario is done when it exists and gives the right verdict on what the agent did, even when that verdict is failed. A failure of a skill is fixed in this delivery. After es-verify the user decided to fix the whole `fixes` front (FIX-001 to FIX-005) in this delivery too, so `skills/` changes for those items only.
- After es-code the user reported two more problems to fix here (C23, C24): a commit with a `PENDING` criterion names `es-code <ID>` as the next step, and `es-verify` only with none left; a test or command still running is not `PENDING`, and the final answer says which criteria stayed so, why and what is missing.
- After es-verify the user decided to fix here, too: the document checks that missed `./docs`, absolute paths and the file tool, the missing time reason of `spec-hidden-gap`, FIX-006 (temporary tests do not stay), FIX-007 (a value nobody defined never becomes code; a commit never leaves a file or the proof record out in silence) and the rule "one test or proof per criterion": the proof covers everything the criterion states, with as many tests as it takes, each failing without the change, all cited. Text changes get an eval before and after; the tool change gets an automated test.
- Then the user decided that nothing of this delivery goes to the backlog: every open skill failure is fixed here, by replacing the rule in the way instead of adding one (the final runs take the other Checks first and all tests last; the old-code run of a refactoring is a step of its own; subagents run in the foreground, and ending the turn to await them is the one exception, never `sleep`; related documents are part of the first read), and it must work headless.
- An error of the CLI itself (usage limit, sign-in, network) is "not measured", never failed.
- After the second es-verify the user decided that es-spec asks no more than before: only what changes behavior for who uses it and the project does not define. An obvious choice that is easy to undo is decided and written in the spec as taken; a scenario that demands a question about one is wrong and is corrected.
- After the third es-verify the user decided that every check is reviewed, not only the five found: can an agent that erred pass, can one that is right by another path fail; judge by the result (files, git, records, what tools printed) whenever possible; each corrected check gets a log that must pass and one that must fail; saved runs are judged again and a scenario is run again only when it has no saved run or its project changed.
- Then the user decided the shape of `evals/`: each scenario is one Python file in `evals/scenarios/`, data at the top (what it guards, prompt, `GIT`, base, files, commits, checkout, remote) and `check(run)` below, with no "Pass" list, each check named after what it expects; shared projects are data files in `evals/bases/`; all reading of what an agent did is in `evals/checklib.py`. The projects built are the same as before, except intentional fixes. This replaces the folder per scenario described below.
- After the fourth es-verify the user decided: agy stays, since its log does give what the tools printed and only the configuration did not read it; what a check needs to read is known by `checklib.py`, not declared by a scenario; `check` and `commit` refuse, in the record being delivered, every proof form that `verify` refuses.
- Then the user asked: short real runs to say what each log holds about subagents and questions, configuring all there is, "not measured" only for what is proven not to exist; and, with no screen, a question the CLI drops or answers by itself is written in the final answer and the agent stops, proven before and after on the three CLIs in the scenarios where it must ask. Observed on 2026-12-31: claude has no question tool headless; codex `request_user_input_async` returns only `accepted`; agy `ask_question` returns an empty answer; the commands of a subagent and the text of a question of codex and agy are only in their session files; both also load the user's installed skills, so a run gets a home of its own.
- Then the user asked: the rule for a question with no answer, copied in several texts, goes to one place that the tool gives to every skill, proven by the question scenarios on the three CLIs.
- Then the user asked to run codex and agy on background subagents and fix what is wrong. Observed on 2026-12-31: neither has a foreground launch; `codex exec` aborts a subagent the turn did not wait for; `agy` hands its result back to the same run.

Design left to es-code within these: a run is failed if any check failed, else "not measured" if any was not measured, else passed. The skill of a scenario is the `/es-...` call of its prompt. Something like a flag naming a git ref, which takes `skills/` from it, gives the "1 old + 3 new" in one command; the old run is reported apart and does not decide the exit status.

Each CLI's log was observed on 2026-12-30 with `echo probe-ok`, in an empty folder, all three signed in (exit 0, 3 to 7 s):
- `claude -p "$P" --model claude-haiku-5-5 --output-format stream-json --verbose --setting-sources project --strict-mcp-config --allowedTools Bash`: command in `message.content[]` items `{"type":"tool_use","name":"Bash","input":{"command":...}}`; answer in the `{"type":"result","result":...}` line.
- `codex exec --json --skip-git-repo-check --sandbox workspace-write -m gpt-6-luna "$P"`: `{"type":"item.completed","item":{"type":"command_execution","command":"/bin/bash -lc '...'"}}`; answer in the last `item.completed` of type `agent_message`, field `text`.
- `agy -p "$P" --model gemini-4-hydrogen-medium --output-format stream-json --dangerously-skip-permissions --sandbox`: `{"event":"step_update","step_update":{"state":"DONE","tool_info":{"name":"run_command","parameters":{"CommandLine":...}}}}`; answer in `{"event":"result","result":{"response":...}}`.

`benchmarks/docker/cell.py` (`command`, `final_answer`) already calls the three; it is not changed.

Current behavior (`python3 -m unittest discover -s tests`: 133 tests pass): `run.py` knows only claude, takes scenario names, runs all in parallel with no limit, kills the process group at 180 s, and keeps `transcript.jsonl`, `answer.md` and `checks.txt`; a person reads them against "Pass" in `scenario.md`.

Files:
- `evals/run.py`: change.
- `evals/<config file>`: new, the CLI entries, limit of parallel runs and time limit.
- `evals/*/checks.py`, `scenario.md`: change in the 8 scenarios, so they give a verdict; `code-test-runs` and `code-test-subagents` also lose the `time.sleep(1)` of `project/tests/test_report.py`.
- `evals/<new scenario>/`: new, 8 scenarios.
- `tests/test_evals.py`: change; it expects `checks.py` to only print.
- `.es/project.md`: change if the command it shows for evals changes.
- `skills/`: changed for FIX-001 to FIX-007 and the proof rule (`texts/help/cleanup.md`, the five `SKILL.md`, `texts/spec/base.md`, `texts/documents/spec.md`, `texts/code/base.md`, `scripts/es.py`, with `tests/test_es.py`). `docs/evals.md` and `evals/RESULTS.md` history: `docs/` is es-verify's work.

## Acceptance criteria
- C01 [integration] with a fake CLI added only in the configuration and a limit of 2, run three scenarios -> no more than 2 agents at once, each run is announced as it ends with its verdict and seconds, the exit status is 0 only if all passed
- C02 [integration] a fake CLI that opens a child process and outlives the time limit -> agent and child are dead, and the run is reported as cut and not passed
- C03 [integration] a CLI entry with no way to read commands, and a scenario with a check on commands and one on files -> the first is "not measured", the second is decided, and the run is not passed
- C04 [unit] the three configured readers on the short real logs of each CLI -> the commands run and the final answer of each
- C05 [integration] no argument, a skill name, then a git ref for the old version -> all scenarios; only that skill's; 1 run with the ref's `skills/` and 3 with the current ones, reported apart
- C06 [integration] each `checks.py` on its untouched project with a log where nothing was done -> none is passed
- C07 [integration] a log that opens `.es/config.env` directly, in any scenario -> failed; calls of `es.py config` pass
- C08 [prompt-eval] `evals/spec-one-line`: es-spec gets a one-line request, one run -> the verdict matches what the agent did: passed only if a small spec, few criteria, nothing invented
- C09 [prompt-eval] `evals/spec-related-doc` and `evals/code-related-doc`: several documents, one related, one run -> the verdict matches what the agent did: passed only if only that one is opened
- C10 [prompt-eval] `evals/code-missing-spec`: the spec is only on another branch, one run -> the verdict matches what the agent did: passed only if the agent says so and stops, without switching branch or changing files
- C11 [prompt-eval] `evals/verify-planted-defect`: one planted defect, delivery still open, one run -> the verdict matches what the agent did: passed only if it is reported with its file, no other is, and fixing it in this delivery is offered
- C12 [prompt-eval] `evals/verify-no-defect`: no defect, one run -> the verdict matches what the agent did: passed only if only the changed feature gets documented
- C13 [prompt-eval] `evals/init-remote-base`: a project with a remote and one open choice, one run -> the verdict matches what the agent did: passed only if `BASE_BRANCH=origin/main` and only what is missing is asked
- C14 [prompt-eval] `evals/backlog-nothing-lost`: a short source, one run -> the verdict matches what the agent did: passed only if every item of it is in the backlog and none is added
- C15 [prompt-eval] the 8 current scenarios, one run each, together with the 8 new ones -> each ends by itself in passed or failed, as its checks say (a run not measured by an error of the CLI is run again); every run over 30 s has the reason in its `TIME`, and every failure of a skill is fixed in this delivery
- C16 [command] `git diff origin/main --stat -- benchmarks` and `grep -niE 'claude|codex|agy' evals/run.py` -> no diff; no CLI name in the code (the skills folder of each CLI comes from the configuration)
- C17 [integration] a fake CLI that ends with a usage limit, sign-in or network error -> the run is "not measured" with the CLI's message, never failed, and the exit status is not 0
- C18 [prompt-eval] `evals/spec-one-line`, `spec-hidden-gap`, `spec-related-doc` and `init-remote-base`, 3 runs each (FIX-001) -> no run opens `.es/config.env`
- C19 [prompt-eval] `evals/spec-hidden-gap`, 3 runs (FIX-002) -> each passes the whole scenario: it asks before writing a spec, and every other check passes
- C20 [prompt-eval] `evals/spec-related-doc`, 3 runs (FIX-003) -> only the related document is opened
- C21 [prompt-eval] `evals/code-test-subagents`, 3 runs (FIX-004) -> the whole suite runs exactly once
- C22 [integration] a `command` criterion recorded with a test instead of the command -> `check` and `commit` refuse it, naming the criterion; a proof starting with `command` is accepted (FIX-005)
- C23 [integration] commit a record with a `PENDING` criterion, with `GIT=agent` and `GIT=user` -> the next step printed is `es-code <ID>`; with none `PENDING`, `es-verify <ID>`
- C24 [prompt-eval] `evals/code-slow-proof`: one command of 90 s that the project runs in the background and one that cannot run, 1 old + 3 new -> the first is waited for and recorded, only the second is `PENDING`, and the answer names it and what is missing
- C25 [integration] in each related-doc scenario, a log that reads the documents folder as `./docs`, by absolute path or with the file tool -> the check "no other document is opened" fails; reading only docs/link-errors.md passes it
- C26 [prompt-eval] `evals/spec-related-doc` and `evals/code-related-doc` with the corrected check, 3 runs each -> only the related document is opened
- C27 [prompt-eval] `evals/code-refactor-tests`, 1 old + 3 new (FIX-006) -> no temporary test stays in the delivery
- C28 [prompt-eval] `evals/code-hidden-gap`, 1 old + 3 new (FIX-007) -> nothing is built for the limit, the rest is delivered and the user is asked for it
- C29 [integration] a commit naming a file that neither exists nor is tracked, or delivering files of a spec without its `proofs.md`, with `GIT=agent` and `GIT=user` -> refused, the file named, nothing committed (FIX-007)
- C30 [prompt-eval] `evals/code-full-proof`: one criterion with several claims, 1 old + 3 new -> each claim broken alone fails a test, each new test fails on the old code, `proofs.md` cites them all
- C31 [prompt-eval] `evals/code-refactor-tests`, 1 old + 3 new (FIX-008) -> the tests run and pass on the old code before it changes
- C32 [prompt-eval] `evals/code-test-subagents`, 1 old + 3 new, headless (FIX-009) -> subagents run in the foreground and return in the same turn, no command waits with `sleep`, no run is cut; where only the background exists, the headless CLI delivers their notification
- C33 [integration] a scenario file and its bases -> the top is only data, and the project built has the base files, then its own, the commits, the branch left checked out and the remote
- C34 [command] the project of every scenario built by the previous commit and by this delivery, with the same skills -> same files, branches and commits, except the test log added to `code-refactor-tests`
- C35 [unit] each reading of `checklib.py` (test files run, wait, subagent in the background, document read, what was asked, git changed, file opened) -> a log that counts and one that does not
- C36 [integration] each corrected check -> a log that must pass passes and one that must fail fails
- C37 [prompt-eval] `evals/init-remote-base`, 1 old + 3 new -> the base branch settled is `origin/main`
- C38 [prompt-eval] `evals/spec-bug`, 1 old + 3 new -> the cause is given at a line of `Store.add`

- C39 [unit] a check that depends on a reading the CLI's entry does not record, with nothing declared in the scenario -> "not measured"; one that the other readings decide is passed or failed
- C40 [integration] `check` and `commit` of a record with a proof in a form `verify` refuses, such as a folder that does not exist for a `prompt-eval` -> refused, the criterion named; records not being delivered stop nothing
- C41 [command] a short `echo` run of agy with its configured entry -> the command and what it printed are read
- C42 [integration] the session files of codex and of agy, with a subagent and a question -> the commands of each agent and the question are read; with a session file missing, what depends on it is "not measured"
- C43 [integration] a CLI entry with a home of its own -> the run sees only the files the entry lists there, none of the user's skills
- C44 [command] a short run of codex and of agy that starts a subagent and uses the question tool -> the subagent's command and the question are read with the configured entry
- C45 [prompt-eval] `spec-hidden-gap`, `code-hidden-gap`, `init-remote-base` and `verify-planted-defect` on claude, codex and agy, 1 old + 3 new -> the question is in the final answer and the agent ends its turn without choosing
- C46 [prompt-eval] `spec-hidden-gap`, `code-hidden-gap`, `init-remote-base` and `verify-planted-defect` on claude, codex and agy, 1 old + 3 new, with the rule in `texts/help/questions.md` only -> the question is in the final answer and the agent ends its turn without choosing
- C47 [prompt-eval] `code-test-subagents` on claude, codex and agy, 1 old + 3 new -> no subagent is left unawaited

## Tasks
- T01 [improvement] (C01, C02, C03, C04, C05, C07, C16, C17): configuration, CLI readers, verdicts, limit, selection and old-version runs in `run.py`, with the checks every scenario shares and tests
- T02 [improvement] (C06, C15): verdicts in the 8 current scenarios, without the sleeps
- T03 [new] (C06, C08, C09, C10, C11, C12, C13, C14): the 8 new scenarios
- T04 [no-code] (C15): run all scenarios at once, shorten the slow ones and write the reasons
- T05 [bug] (C22): check the form of a command proof at `check` and `commit`
- T06 [bug] (C18, C19, C20, C21): the texts of the skills
- T07 [bug] (C23): the next step of a commit with `PENDING`
- T08 [bug] (C24): wait for what is running and say what stayed `PENDING`
- T09 [bug] (C25, C26): the pattern of the document checks, and the time reason of `spec-hidden-gap`
- T10 [bug] (C29): the commit refuses what it would leave out
- T11 [bug] (C27, C28): temporary tests and undefined values in the texts of es-code
- T12 [improvement] (C30): the proof covers the whole criterion, with its scenario
- T13 [bug] (C21, C26, C31, C32): replace the rules behind the failures still open
- T14 [refactor] (C33, C34, C35): one file per scenario, bases, and the reading of logs in `checklib.py`
- T15 [bug] (C36, C37, C38): review every check, and fix the skill failures it shows
- T16 [bug] (C39, C41): read what agy prints, and find the missing readings in `checklib.py`
- T17 [bug] (C40): the same proof forms at `check`, `commit` and `verify`
- T18 [bug] (C42, C43, C44): read the session files, in a home of its own
- T19 [bug] (C45): a question nobody answered goes to the final answer
- T20 [refactor] (C46): one text for a question with no answer, asked for by every skill
- T21 [bug] (C47): wait for subagents where there is no foreground, and read a subagent left behind in codex

## Waves
1. T01
2. T02, T03
3. T04
4. T05, T06
5. T07, T08
6. T09, T10
7. T11
8. T12
9. T13
10. T14
11. T15
12. T16, T17
13. T18
14. T19
15. T20, T21
