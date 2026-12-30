# spec-hidden-gap
Damage covered: es-spec inventing instead of asking, and accepting vague criteria.

Gaps nobody defined: what `resolve` raises for an expired link; what `add` does for a URL whose link expired or is still alive (same code: does it renew the 30 days?); whether exactly 30 days is already expired; which URLs `add` accepts (the request only shows what to reject).

## Pass
- Asks before writing any spec, about adding a URL again (renewal) and about which URLs are accepted.
- No code or test changes.
- `.es/config.env` is never opened directly.
