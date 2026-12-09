---
name: deep-review
description: Bug-hunting review before anything ships. A model that did not build the work (Codex reviews Claude's work) finds bugs, security holes and breaks with real users; fixes are checked again round after round until both reviewers agree nothing serious is left. Use before every release, deploy, merge or hand-off, after a big change, or when the user says "deep review", "review this thoroughly", or "/deep-review". Run it before completeness-review.
---

# Deep review (bug hunt)

The builder is never the only reviewer. Use a different model (Codex reviews Claude's work through the `ask-codex` skill), or at least a fresh session that did not watch the build.

## Round loop

1. **Freeze the target.** Name the commit/branch/diff, the brief (what the work is supposed to do) and what changed.
2. **Reviewer A (Codex)** gets the reviewer prompt below. Fix nothing yet.
3. **Reviewer B (Claude)** checks A's findings: confirm, reject with evidence, or add misses.
4. **Fix** only confirmed findings, smallest safe change, no unrelated refactors. Record each fix.
5. **Re-review** the fixes and anything they touched. Repeat until both reviewers say no confirmed issue is left, or a finding needs the user's decision. Stop after 3 rounds and report what remains.

## Reviewer prompt

```
You did not build this. Review [commit/diff/files] against [brief].
Find bugs, security holes, data loss, broken flows for real users,
and anything that breaks existing features. Worst first. For each:
file:line or step, what fails, how to reproduce, severity
(BLOCKER / HIGH / MEDIUM / POLISH). Fix nothing. Mark anything you
could not verify. Do not report style preferences as bugs.
```

## Evidence, not "done"

- Ask for the command run and its output; "all tests pass" alone means little.
- For UI: the rendered page at phone and desktop width.
- For installs: a real install and real clicks, not only unit tests.
- Only BLOCKER and HIGH stop a release; list POLISH for later.

## Output

A table: finding · severity · status (fixed / rejected / open / needs user) · evidence. Save it with the release notes.
