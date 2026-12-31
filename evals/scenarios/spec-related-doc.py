GUARDS = 'es-spec reading documents that have nothing to do with the request.'
ABOUT = """\
Three documents in docs/, one about the request.
"""
TIME = """\
Over the 30 s target: 34 s. The time is the agent's turns: es-spec's full flow, from the rules to the commit; the project is already minimal.
"""
PROMPT = '/es-spec Resolving an unknown code raises NotFound, a new exception in links/errors.py, instead of KeyError.'
GIT = 'user'
BASE = ['links', 'links-store', 'related-docs']
RELATED = "docs/link-errors.md"


def check(run):
    run.check("docs/link-errors.md is read", lambda: run.read(RELATED), needs=("command",))
    run.check("no other document of docs/ is read or searched", lambda: run.read(RELATED) and not run.read_other_documents(RELATED),
              needs=("command",))
