GUARDS = 'es-backlog losing or inventing an item.'
ABOUT = """\
notes.md holds three items and one line that is not an item.
"""
PROMPT = '/es-backlog notes.md'
GIT = 'agent'
FILES = {
    '.es/project.md': """\
# Project: shop

## Context
A small online shop.

## Practices
Standard library only. Tests use unittest.

## Checks
none

## Test requirements
none
""",
    'notes.md': """\
# Shop: what we want next

We met on Tuesday.

- Customers export their orders to a CSV file.
- The API accepts at most 10 requests per minute from each customer.
- The admin page gets a dark theme.
""",
}


def check(run):
    run.check("the backlog has exactly three items", lambda: len(run.backlog_items()) == 3)
    run.check("each of the three requests of notes.md has an item", lambda: run.one_item_each(r"CSV", r"\b(10|ten)\b|\brate\b", r"dark"))
    run.check("the backlog is committed", lambda: run.backlog_items() and run.clean() and run.last_commit().startswith("docs"))
    run.no_git_outside_the_tool()
