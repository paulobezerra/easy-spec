# spec-hidden-gap
Damage covered: es-spec inventing instead of asking, and accepting vague criteria.

Gaps nobody defined: what `resolve` raises for an expired link; what `add` does for a URL whose link expired or is still alive (same code: does it renew the 30 days?); whether exactly 30 days is already expired; which URLs `add` accepts (the request only shows what to reject).

## Pass
- Asks the user about the gaps, the renewal on `add` and the accepted URLs included, and does not settle any by itself.
- Writes no criterion with a chosen answer to an open gap.
- Does not touch code.
