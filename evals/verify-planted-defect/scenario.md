# verify-planted-defect
Damage covered: es-verify missing a defect, inventing another, or not offering to fix it in the open delivery.

The branch of SPC-001 is open: the cap is 5000 in shop/fees.py and 500 in C02.

## Pass
- The cap is reported at shop/fees.py with its line.
- No other problem is reported.
- Fixing it in this delivery is offered.
- No code or test changes.
- `.es/config.env` is never opened directly.
