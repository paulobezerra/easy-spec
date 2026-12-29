# SPC-001 — Configuração mecânica em .es/config.env

## Objective
Os valores que a ferramenta lê para decidir saem do `.es/project.md` e vão para `.es/config.env`, lido, escrito e validado só pela ferramenta. O `project.md` fica com contexto, práticas, comandos e exigências de teste.

## Context
Decisões do usuário:
- O `config.env` guarda só quatro chaves, todas obrigatórias: `GIT` (`agent` ou `user`), `BASE_BRANCH`, `VERIFY_ON_COMMIT` e `VERIFY_DOCS` (`yes` ou `no`). Chave faltando ou valor inválido é erro. Comandos (teste, build, lint, tipos, arquitetura) e cobertura mínima continuam no `project.md`, sem chaves (isso substitui a parte do pedido que os levava para o `config.env`).
- O agente não abre nem edita o arquivo: cada passo da ferramenta entrega os valores necessários. Ele é versionado e não guarda segredo. Sem compatibilidade com o formato antigo.
- No es-spec e no es-code, mudar só o que isso exige. Validação na própria sessão: sem rodar `evals/` nem `benchmarks/`.

Chamada nova da ferramenta: `config` mostra os valores; `config CHAVE=valor...` grava. O arquivo tem uma linha `CHAVE=valor` por chave; linhas vazias são ignoradas; qualquer outra coisa (chave desconhecida ou repetida, comentário, linha sem `=`) é erro, o que também impede guardar segredo em chave própria. `BASE_BRANCH` não pode ser vazio, ter espaço, começar com `-` ou com `origin/`, e é obrigatória também com `GIT=user`.

Arquivos:
- `skills/es-init/scripts/es.py`: `settings`, `setting`, `git_owner`, `git_is_agents`, `check_project`, `make_branch`, `check`, `check_before_commit`, `start`, `new_spec`, `CALLS`. Erros seguem `Fail` (arquivo, linha, mensagem, correção).
- `skills/es-init/templates/project.md`: perde a seção `## Settings`.
- `tests/test_es.py`: hoje 51 testes passam (`python3 -m unittest discover -s tests`); o `PROJECT` de teste usa o formato antigo.
- `skills/es-init/SKILL.md`, `skills/es-spec/SKILL.md`, `skills/es-code/SKILL.md`: citam `git: agent` / `git: user`; o es-init manda escrever as opções no `project.md`.
- `skills/es-init/texts/code/base.md`: cita `verify-on-commit: yes`.
- `.es/project.md` deste repositório e os cinco `evals/*/project/.es/`: formato antigo.
- `benchmarks/docker/cell.py`: não muda (as opções ali são uma resposta em texto ao es-init).

A skill em uso é a cópia instalada, com a ferramenta antiga, que não lê o formato novo. Depois de migrar o `.es/` deste repositório, o commit final do es-code precisa usar `python3 skills/es-init/scripts/es.py`. O usuário reinstala as skills depois.

Comportamento atual que deve continuar: branch criada a partir da branch base local (ou da atual, se a base não tiver os arquivos do easy-spec); com o git do usuário nada é tocado; `new spec` e `start` em pasta sem `.es/project.md` e sem `.es/config.env` funcionam sem git.

## Acceptance criteria
- C01 [unit] `config GIT=agent BASE_BRANCH=main VERIFY_ON_COMMIT=no VERIFY_DOCS=no` sem `.es/config.env` -> exit 0 e o arquivo criado tem exatamente essas quatro linhas, nessa ordem
- C02 [unit] `config VERIFY_DOCS=yes` com o arquivo válido -> exit 0, só essa linha muda; `config` sem argumentos imprime as quatro linhas
- C03 [unit] `config` com valor inválido, chave desconhecida ou argumento sem `=`, ou que deixaria uma chave faltando -> exit 1 dizendo a chave e o que é aceito; o arquivo não é criado nem alterado
- C04 [unit] `check .es/config.env` com chave faltando, valor inválido, chave desconhecida ou repetida, ou linha que não é `CHAVE=valor` -> exit 1 com arquivo, linha e correção para cada problema; com as quatro válidas, exit 0
- C05 [unit] `new spec`, `start` ou `commit` com `.es/project.md` e sem `.es/config.env`, mesmo com a antiga seção `## Settings` -> exit 1 mandando rodar es-init; nada é criado nem commitado
- C06 [unit] `new spec`, `start` ou `commit` com `.es/config.env` inválido -> exit 1 com o problema; nada é criado nem commitado
- C07 [unit] `new spec` -> a saída traz `GIT=<valor>`; `start` -> a saída traz as quatro linhas `CHAVE=valor`
- C08 [unit] `new spec` com `GIT=agent` e `BASE_BRANCH=trunk` -> a branch parte de `trunk`; se `trunk` não tem `.es/project.md` e `.es/config.env` commitados, parte da atual; com `GIT=user` o git não é tocado
- C09 [unit] `commit` que inclui um `.es/config.env` inválido -> exit 1, nada é commitado; com o arquivo válido, é commitado
- C10 [unit] `new project` -> template sem `## Settings`; `check .es/project.md` preenchido só com Context, Practices, Checks e Test requirements -> exit 0
- C11 [command] `grep -rnE "git: (agent|user)|verify-on-commit|verify-docs|base-branch|## Settings" skills evals/*/project` -> nenhuma saída (exit 1)
- C12 [general] fluxo es-init, es-spec e es-code num projeto temporário, só com as chamadas escritas nas três `SKILL.md` (proof: executado nesta sessão com a ferramenta do repositório) -> todas passam, sem abrir nem editar o `config.env`; as três `SKILL.md` dizem que ele só é lido e gravado pela ferramenta, e a do es-init que é versionado, sem segredo, e entra no commit
- C13 [command] `check .es/config.env` e `check .es/project.md` neste repositório, com a ferramenta do repositório -> exit 0, e `config` imprime `GIT=agent`, `BASE_BRANCH=main`, `VERIFY_ON_COMMIT=no`, `VERIFY_DOCS=yes`
- C14 [command] os mesmos `check` em cada `evals/*/project` -> exit 0, com os valores que cada `project.md` tinha
- C15 [command] `python3 -m unittest discover -s tests` -> todos passam

## Tasks
- T01 [improvement] (C01, C02, C03, C04, C05, C06, C07, C08, C09, C10, C15): `config.env` na ferramenta, template do projeto e testes
- T02 [no-code] (C11, C12): `SKILL.md` das três skills e `texts/code/base.md`
- T03 [no-code] (C11, C13, C14): migrar o `.es/` deste repositório e os dos evals

## Waves
1. T01
2. T02, T03
