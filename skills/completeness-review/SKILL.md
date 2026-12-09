---
name: completeness-review
description: Find what is MISSING, not what is broken. Walk every step a real user needs from the brief and confirm it exists and works end to end; build whatever is missing. Use after deep-review and before calling any feature, release or install "done", or when the user says "completeness review", "is anything missing", or "/completeness-review".
---

# Completeness review

A bug hunt cannot find a bug in something that does not exist. This review goes back to what the work is supposed to do.

## Steps

1. **List the journeys.** From the brief and the user's request, write every user journey as numbered steps, each with its start, actions, durable result and the way back when something fails. Include the non-happy paths: wrong input, no internet, empty state, first-time user, phone screen.
2. **Walk each step for real.** Use the actual app, page or install, as the real user would (a fresh account or folder where possible). For each step mark: ✅ works · ⚠️ works with a problem · ❌ missing or dead end.
3. **Check the edges people forget:** sign-in/sign-out, emails and notifications sent, saved data visible after reload, help text and errors in plain words, mobile layout, admin side of the same flow, rollback path.
4. **Build what is missing**, smallest complete piece, then re-walk that journey. Missing items that change scope or cost go to the user first.
5. **Done only when** every journey step is ✅, or each ⚠️/❌ is listed with an owner and date.

## Output

```
Journey | Step | Result (✅/⚠️/❌) | Evidence (screenshot/URL/command) | Fix or owner
```

Deep review first, then completeness. Together they take work from "it runs" to "it's done".
