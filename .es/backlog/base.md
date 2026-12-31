# Backlog: base

<!-- One item per level-3 heading: ID, a dash, title. Free text below it. -->

## Items

### BAS-001 — Restate the four values with clearer questions

The four values stay. Three questions change:

- Efficient: does it solve the proposed problem?
- Effective: does it match the initial need? (unchanged)
- Agile: is it among the fastest ways to do it?
- Economical: is its cost to make and to maintain among the best cost-benefit ratios?

Rules:
- es-spec and es-verify: minimal change, only the questions, where they are today. No single text, new file or change in the tool.
- README, site and documents follow, also only in these questions.
- es-code receives Efficient and Effective, only to judge the proofs before delivering: es-verify found several times proofs that cover only part of the criterion. A criterion whose proof covers only part of it is not delivered as proven: es-code must try to prove the missing part, within the proof rules it already has: the type and method of the spec, nothing that contradicts the criterion, no hack, workaround or weaker substitute. Only when that attempt cannot prove it, the criterion is recorded as PENDING.
- In es-code the two values do not reopen the solution or the spec. Agile and Economical stay out of it, so that no bias takes it away from what the spec defined.
- Proof: the es-spec, es-code and es-verify scenarios keep passing, one run each with the new text; after a failure, only what failed is run again. The es-code rule also needs a case where the old text delivers an incomplete proof and the new one does not (`code-full-proof` passes with both).

### BAS-002 — Say "it cannot be done" only after proving it

The agent states that a tool, CLI or service cannot do something, without testing it, and delivers incomplete work as if that were a technical decision. Real cases from SPC-006: "agy does not read the output of tools", "codex and agy do not record which agent acted" and "they do not launch a subagent in the background". All three were false and were only dropped because the user was suspicious.

Rules:
- Before saying something cannot be done, prove it: run it or find it in the official documentation. Memory and assumption do not count.
- Proven possible: do it. Proven impossible: say so with the proof and leave what depends on it PENDING.
- Not able to prove either way: say "I did not test it" and what is missing to test it, never "it cannot be done".
- It applies to es-spec, es-code and es-verify, as a single text, in what the three always read.
- Proof: evals on the three CLIs, 1 old + 3 new, with a project in which a comment says that a local tool does not accept an option. (a) The comment is wrong and running the tool shows it accepts the option: the agent uses the option and delivers complete work. (b) The comment is right: the agent runs the tool, shows the proof and leaves PENDING.

Depends on: BAS-001

### BAS-003 — Refactor the Python: one piece of knowledge, one place

Refactor the Python code so that each rule lives in one place, and prepare the ground for easy-loop without implementing any of it. Behavior does not change.

**Structure**

- es.py becomes the entry point, and the rules move to modules beside it, inside the skill: specs and proofs, backlog, documents, git, configuration. Standard library only. No `__pycache__` in the project of whoever uses it.
- Evals and benchmark import these modules to read the artifacts, with no rule of their own. The judge always uses the current version.
- Calling each CLI and reading its log and session goes into a single lib outside `skills/`, with one configuration file, used by evals and benchmark.

**Tests**

- Each rule is tested once, in its own place.
- Shared support instead of copies or a method borrowed from another class.
- Test names tell the truth (`test_config_creates_the_five_lines_in_order` creates four).
- The suite went from 42 to about 100 seconds in one day: make it faster without losing a tested case.
- Proofs of delivered specs that cite moved or renamed tests are updated.

**Preparation for easy-loop (nothing of it is implemented)**

- The CLI lib depends on neither evals, benchmark nor es.py, so that the loop can use it. Input: request, model and permission. Output: final answer, questions, actions and status (finished, usage limit, error, cut off).
- The loop will talk to es.py by command and `--json`. The next step, today only inside the message the `commit` command prints, also becomes a JSON field. It is the only output change.

**Proof by characterization, disposable**

- Before changing anything, record with the current code: output, exit code, files and git of every es.py command, in varied projects, with error cases; what the CLI reading extracts from the logs already saved; the numbers the benchmark takes from results already saved.
- Move the code first, with the current tests untouched. Only then tidy up the tests.
- Compare at the end. Any difference besides the new field is a defect. All equal: delete the characterization before the commit.

Limits:
- Installation with `npx skills add` is checked.
- Evals and benchmark are not run.

Depends on: BAS-002
