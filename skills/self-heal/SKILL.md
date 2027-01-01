---
name: self-heal
description: "Apply the top fixes from the last review or /validate report, then check again."
disable-model-invocation: true
---

# Self-heal

1. Take the top one to three fixes from the latest report, regressions first. Check each against the
   code: a wrong finding gets a reason, not a change.
2. Apply only those fixes. Add a test that fails without each one where possible.
3. Build, run the tests, and repeat the check that found the problem.
4. After three rounds without a clean result, stop and report what you tried.
