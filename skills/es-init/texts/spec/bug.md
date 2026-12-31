## Bug
Common error: patching where the symptom shows. The patch passes one example and the cause stays.
- Reproduce it first; do not fix it. In Context: how you reproduced it, the root cause with file and line (the number read with `grep -n`, never counted), shown by a run, and who else uses that code.
- The first criterion is the reported symptom: the reporter's input and the right result. Add what must keep working for the other users of that code, where the project checks do not cover it.
- Do not ask what the symptom already defines: the reported wrong result tells the right one. Ask only when two results would both solve the report.
- Fix the cause once, where all affected paths pass. Another defect, or the same one elsewhere: leave it out and name it in your final answer, not as a question.
- No task refactors code the request does not name.

Right: `C01 [unit] two overdue invoices of 80 for one customer -> total late fee 100`
Wrong: `C01 the fee bug is fixed`
