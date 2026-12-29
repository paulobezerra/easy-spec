## migration
Common errors: calling it proven because it ran on an empty database, and resetting the database to get past an error.
- On a disposable database: apply the previous schema, insert rows in the old shape including the awkward ones (nulls, duplicates, longest values), then migrate.
- Compare row counts, nulls and converted values before and after. Run the rollback if the project has them.
- Incompatible change in steps: add, migrate the data, remove later.
- Never reset, drop, recreate or force an existing database to make it pass, and check which database the connection points to before running. A tool asking to lose data is a stop: ask the user.

Right: 3 users before, 3 after, none with a null `name`.
Wrong: `migrate reset && migrate deploy` -> exit 0

Proof: `- C05: test/migration.test.js - keeps every user`
