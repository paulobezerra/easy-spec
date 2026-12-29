# Sources behind the specific texts

Consulted on 2026-12-29, **through web search summaries**: the papers and pages were not read in full,
and several are preprints or vendor blogs. This file is not part of any skill.

| Text | What it took | Sources |
|---|---|---|
| unit, integration | agents add more mocks; weak oracles (not-null, mock called) | https://arxiv.org/abs/2602.00409 · https://arxiv.org/html/2606.18168v1 · https://arxiv.org/pdf/2607.12068 |
| api | object-level authorization: try another user's resource | https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authori%7Aation/ · https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/12-API_Testing/02-API_Broken_Object_Level_Authorization |
| ui | user-facing locators, web-first assertions, no fixed waits, isolation | https://playwright.dev/docs/best-practices |
| migration | expand and contract; agents that reset or dropped databases | https://www.prisma.io/docs/orm/prisma-migrate/workflows/expand-and-contract · https://www.prisma.io/blog/2026-in-review-claude-dropped-my-database |
| bug | plausible patches built on a wrong reading of the cause; reproduction first | https://arxiv.org/pdf/2609.04909 · https://arxiv.org/pdf/2506.08311 |
| refactor, characterization | behavior-preserving small steps; regressions when agents restructure | https://refactoring.com/ · https://arxiv.org/pdf/2610.33343 |
| new, improvement | unrequested changes and unverified self-reports | https://arxiv.org/pdf/2605.29442 · https://arxiv.org/pdf/2603.24755 |
| no-code, command, general | invented flags and overstated defaults; check against the binary | https://arxiv.org/pdf/2609.39909 · https://arxiv.org/pdf/2506.08320 |
| prompt-eval | grade the outcome, not the transcript; repeated trials | https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents |

Not found in the search, written from general engineering practice: characterization tests (M. Feathers,
*Working Effectively with Legacy Code*), and "exit 0 with nothing run" in the command text.
