## unit
Common errors: tests that pass whatever the code returns, and mocks standing in for the thing under test.
- Call the public function with the criterion's input; compare with its exact value. "Not null", "no error thrown", "was called" and a snapshot alone prove nothing.
- Write the expected value from the spec, never copied from what your code returned.
- Mock only what is outside the unit (network, clock, another service). Never the rule, never a pure function of the project.
- Time, randomness and order are fixed by the test.

Right: `assert.equal(lateFee([80, 80]), 100)`
Wrong: `assert.ok(lateFee([80, 80]))`

Proof: `- C01: test/fees.test.js - caps the fee per customer`
