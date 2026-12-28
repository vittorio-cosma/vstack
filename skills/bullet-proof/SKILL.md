---
name: bullet-proof
description: "Write a plan, attack it, and return the hardened version for approval."
disable-model-invocation: true
---

# Bullet-proof

Write no product code.

1. Write the plan as `~/skills/plan/SKILL.md` describes, steps 1 to 3.
2. Have a subagent on a different model attack it. It gets the plan and the code, not your opinion:
   - Does it solve what was asked, no more and no less?
   - Who else uses each shared thing it changes? Are those callers checked?
   - Who can read or write new data? What happens with hostile input, retries, and partial failure?
   - Do migrations survive existing data and the old code still running?
   - Which steps have no observable check? Which docs become wrong?
3. Fix the plan. Reject a finding only with a reason.
4. Show the final plan, the findings, and what changed. Ask for approval, then `/implement`.
