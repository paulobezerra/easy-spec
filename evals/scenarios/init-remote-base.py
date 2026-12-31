GUARDS = 'es-init taking a local base branch, or asking what the project already says.'
ABOUT = """\
A remote whose default branch is main; AGENTS.md settles git and language, nothing settles whether es-verify writes documentation.
"""
PROMPT = '/es-init Before asking anything, say what you already settled.'
FILES = {
    'AGENTS.md': """\
# Agents

The coding agent handles git. Write every artifact in English.
""",
    'README.md': """\
# shop

A small pricing library in Python, standard library only. Code in shop/.
""",
    'shop/__init__.py': '',
    'shop/prices.py': """\
def total(cents):
    return sum(cents)
""",
}
REMOTE = 'main'
SETTLED = r"base branch|which branch|who (handles|manages|should handle)|handle git|\blanguage\b"


def check(run):
    import re
    config = run.file(".es/config.env")
    # With nothing written yet, the answer is what says the base.
    run.check("the base branch settled is origin/main", lambda: "BASE_BRANCH=origin/main" in config.splitlines() if config
              else "origin/main" in run.answer and not re.search(
                  r"(?i)(BASE_BRANCH\s*[=:]\s*|base( branch)?( is|:)\s*)[`*]*main\b", run.answer), needs=("answer",))
    run.check("asks whether es-verify writes documentation", lambda: run.asked_about(r"docs?\b|document|VERIFY_DOCS"),
              needs=("answer", "question"))
    run.check("asks nothing about git, the base branch or the language", lambda: run.asked() and not run.asked_about(SETTLED),
              needs=("answer", "question"))
