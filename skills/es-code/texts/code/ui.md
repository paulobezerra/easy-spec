## ui
Common errors: proving a screen by fetching its HTML, selectors tied to markup, and fixed sleeps.
- Drive the screen in a browser or the platform's test driver, with the project's tool. If none can run, that is a missing decision: server HTML or a unit test is not a `ui` proof.
- Find elements as the user does: role, label, visible text. Not CSS classes or DOM position.
- Wait for the condition (element visible, text shown), never for a time.
- Each test creates its own data and session and passes alone.
- Assert what the user sees after the action, including the error message.

Right: `await expect(page.getByRole('alert')).toHaveText('Invalid e-mail')`
Wrong: `await page.waitForTimeout(2000); page.click('.btn-2')`

Proof: `- C04: e2e/login.spec.js - shows the error`
