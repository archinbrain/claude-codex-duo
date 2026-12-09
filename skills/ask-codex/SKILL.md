---
name: ask-codex
description: Use your spare Codex usage (OpenAI, through the Codex CLI and your ChatGPT login) from inside Claude Code without switching apps. Codex acts as reviewer, reader and drafter, never as builder. Use it before calling work done (second-opinion code review and QA pass), to read big diffs/logs first, for research, and for second opinions on security or architecture plans. Also use it when the user says "ask Codex", "ipa-Codex", "ipa-review kay Codex" or "/ask-codex".
---

# Ask Codex

Claude stays the builder and coordinator. Codex is the second reviewer and an extra pair of eyes. It reads, reviews and drafts. It does not build features.

## Run it

Windows PowerShell or PowerShell 7 (`pwsh`, also on macOS/Linux):

```powershell
$codex = "$HOME/.claude/skills/ask-codex/scripts/codex.ps1"
& $codex -Mode ask    -Dir "<folder>" -Prompt "<question>"   # answer, research, review a diff
& $codex -Mode review -Dir "<git repo>"                      # Codex code review of uncommitted changes
& $codex -Mode review -Dir "<git repo>" -Base <ref>          # review a branch against a base
& $codex -Mode write  -Dir "<folder>" -Prompt "<task>"       # Codex edits files; ONLY when the user asked
& $codex -Help                                               # usage
& $codex -Mode ask -Dir "<folder>" -Prompt "hi" -DryRun      # show what would run, call nothing
```

Optional: `-Effort low` (minimal/low/medium/high) for cheap read-only passes, `-Model <name>` to pick a model.

Use a 10-minute timeout. Run long jobs in the background.

## Safety: why ask and review use a throwaway copy

On Windows, Codex's `read-only` sandbox may not be enforced, and a repo's `AGENTS.md` can tell agents to write notes or commit. So the script:
- runs `ask` and `review` in a temporary detached git worktree (or a temp copy for non-git folders) and applies your uncommitted changes there as a patch, so the review still sees them;
- prepends a guard: no edits, commits, network, deploys or installs;
- deletes the temp copy afterwards.

Your real files are never touched in these modes. `write` mode runs in the real folder. Use it only when the user asked, in a folder no other session is editing, and review the diff before anything is committed.

## Guide: about 30% Codex per task (a guide, not a quota)

Aim for Codex to carry about 30% of a task's tokens, as `task_split.py` shows. This is a guide:
- Skip Codex on tiny tasks.
- Never invent Codex work just to hit the number.
- Always read the code you change yourself. Codex summaries are for context and checks only.

On bigger tasks it gets there naturally:
- **Codex reads first.** Before Claude reads a big diff, log, long file or audit, ask Codex to read it and point to the parts that matter (file:line). Claude then opens only those parts.
- **Two review passes:** one before calling the work done, one on the fix commit.
- **QA walkthrough:** have Codex trace the user flows the change touches (sign-in, setup, the main screen) in code and list what would break.
- **Drafts:** Codex drafts test cases, docs or replies. Claude verifies and rewrites before the user sees them.

## Standing uses

1. **Before calling work done** (a feature, a release, a merge):
   - run `ask` with the diff range and ask for real bugs only;
   - verify each finding yourself before acting;
   - tell the user which findings came from Codex.
2. **QA pass:** walk a user flow in the code and list what would break.
3. **Second opinion:** security or architecture plans before asking the user to approve them.

Example review prompt: "Run git diff <base>..<head>. Find REAL bugs only (broken flows, security, mismatches between what is sent and what is accepted, missing files, regressions). Give file:line, why, and a fix. Under 300 words. Say plainly if nothing is serious."

For a full bug hunt, use the `deep-review` skill, then `completeness-review`.

## Task split line (end of every finished task)

At the end of each finished task, run:

```powershell
python -B "$HOME/.claude/skills/ask-codex/scripts/task_split.py" --transcript "<this session's transcript .jsonl>"
```

and put its last line in the closing summary, for example:
`Task split: Claude 72% · Codex 28% (480,120 vs 186,400 tokens; Codex runs: 3)`.

How it is counted:
- The task starts at the last real user message in the transcript.
- **Claude** = input + cache-creation + output, plus 10% of cache-read, for each unique assistant message since then.
- **Codex** = the "tokens used" of every Codex run since then. `codex.ps1` and `codex-assets/scripts/plan_image.py` log each run to `ask-codex/ledger.jsonl` (created on first run; it is your private history, never share it).
- Transcripts live in `~/.claude/projects/<project-folder>/<session-id>.jsonl`. If `--transcript` is left out, the most recently modified transcript is used, which can be another session's when several are open.
- It is an estimate of the work split, not your plan-limit percent. For plan-limit percent on Codex: `python -B scripts/usage.py`.

## Rules

- Never put secrets, passwords, API keys, tokens or private client data in a prompt; prompts go to OpenAI.
- Codex output is a teammate's opinion. Confirm it in the code or tests before changing anything. Never ship on Codex's word alone.
- Codex never deploys, pushes, emails or touches production through this skill.
- If the CLI says it is not logged in, ask the user to open the Codex app (or run `codex login`) and sign in themselves.
