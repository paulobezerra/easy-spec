## api
Common errors: checking only the status, calling the handler instead of the route, and testing only the owner.
- Send a real HTTP request to the application or its test server, through routing and authentication.
- A test that starts a server builds it first, stops waiting as soon as the process exits, showing its output, and leaves nothing running.
- Assert status, the body's values, and the effect: read back what was written. A refused request must have changed nothing.
- Protected route, as the criteria require: no login, a user without permission, and a user asking for another user's resource by its ID.
- A gap in the spec about who may access what is a missing decision.

Right: user B deletes A's link -> 404, and A still reads it.
Wrong: `assert.equal(res.status, 200)` and nothing else.

Proof: `- C03: test/links.api.test.js - another user cannot delete`
