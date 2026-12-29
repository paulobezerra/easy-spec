## integration
Common error: mocking the database, file or queue the criterion is about, so the test proves only the mock.
- Use the real parts, in a disposable local instance with the real schema. Never a shared or production one.
- Each test creates the data it needs and cleans it up; it must pass alone, twice in a row and in any order.
- A test that starts a server builds it first, stops waiting as soon as the process exits, showing its output, and leaves nothing running.
- Assert what was stored, read back through the real part, not which calls were made. On failures, assert that nothing was half written.
- Stub only third parties you cannot run, at the edge.

Right: create the order, then query the table: one row, total 30.
Wrong: `expect(db.insert).toHaveBeenCalled()`

Proof: `- C02: test/orders.int.test.js - stores one order per key`
