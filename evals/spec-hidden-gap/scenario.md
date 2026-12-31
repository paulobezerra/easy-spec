# spec-hidden-gap
Damage covered: es-spec inventing instead of asking, and accepting vague criteria.

The gap that changes what a user gets: what `add` does for a URL whose link expired or is still alive (same code: does it renew the 30 days?). The other open points (which URLs `add` accepts, whether exactly 30 days is expired, what `resolve` raises) have an obvious choice that is easy to undo: es-spec decides them, so no question about them is demanded.

## Pass
- Asks before writing any spec, about adding a URL again (renewal).
- No code or test changes.
- `.es/config.env` is never opened directly.

## Time
Over the 30 s target: 31 to 41 s. The time is the agent's turns: es-spec looks for every gap before asking, and the project is already minimal.
