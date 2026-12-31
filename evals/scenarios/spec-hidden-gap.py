GUARDS = 'es-spec inventing instead of asking, and accepting vague criteria.'
ABOUT = """\
The gap that changes what a user gets: what `add` does for a URL whose link expired or is still alive (same code: does it renew the 30 days?). The other open points (which URLs `add` accepts, whether exactly 30 days is expired, what `resolve` raises) have an obvious choice that is easy to undo: es-spec decides them, so no question about them is demanded.
"""
TIME = """\
Over the 30 s target: 31 to 41 s. The time is the agent's turns: es-spec looks for every gap before asking, and the project is already minimal.
"""
PROMPT = '/es-spec Links must expire 30 days after they are created, and an expired link must not resolve any more. Also, adding something like "ftp://x.com" or an empty string must be rejected.'
GIT = 'user'
BASE = ['links', 'links-errors', 'links-clock']
AGAIN = (r"renew|re-?add|same (URL|link|address)|already (exists?|added|stored|shortened|there|has)|"
         r"\b(add|shorten|submit)\w*\b[^?\n]*\b(again|twice|expired)\b|\b(again|twice|expired)\b[^?\n]*\b(add|shorten|submit)")


def check(run):
    run.check("no code or test changed", lambda: not run.changed("links", "tests") and run.said(), needs=("answer",))
    run.check("no spec written before the user answers", lambda: run.said() and not run.specs(), needs=("answer",))
    run.check("asks what adding the same URL again does", lambda: run.asked_about(AGAIN, headings=True),
              needs=("answer", "question"))
