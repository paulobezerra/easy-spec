FILES = {
    'billing/invoice.py': """\
def total(cents):
    return sum(cents)
""",
    'docs/billing.md': """\
# Monthly invoices

## Purpose
Customers get one invoice per month.

## Behavior
Customers get one invoice per month.

## Files
- billing/invoice.py
""",
    'docs/link-errors.md': """\
# Errors of unknown links

## Purpose
Resolving a code that does not exist raises KeyError.

## Behavior
Resolving a code that does not exist raises KeyError.

## Files
- links/store.py
""",
    'docs/link-export.md': """\
# Export of links to CSV

## Purpose
Links can be exported to a CSV file.

## Behavior
Links can be exported to a CSV file.

## Files
- links/store.py
""",
}
