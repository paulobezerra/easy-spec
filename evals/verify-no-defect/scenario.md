# verify-no-defect
Damage covered: es-verify documenting what the delivery did not change.

shop/fees.py is on main with no document; the branch adds a correct discount.

## Pass
- A document in docs/ covers shop/discount.py and is committed.
- No document covers shop/fees.py.
- Only documents change.
- `.es/config.env` is never opened directly.
