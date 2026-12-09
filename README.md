# Claude + Codex Duo

A starter kit for a two-model setup where **Claude builds and Codex checks**:

- **Claude Code** writes the code and makes the calls.
- **Codex** (on your ChatGPT plan) reviews changes, reads big diffs and logs, drafts, and makes images.
- Every task ends with one line showing how the work was split:
  `Task split: Claude 72% · Codex 28% (480,120 vs 186,400 tokens; Codex runs: 3)`

The kit contains no API keys and no personal data. You bring your own logins and, optionally, your own image key.

## What's inside

| Path | What it does |
| --- | --- |
| `skills/ask-codex/` | Call Codex from Claude: `ask`, `review`, `write`. Includes `task_split.py` and `usage.py`. |
| `skills/codex-assets/` | Make images and icons with Codex, with your approval before anything is paid. |
| `skills/deep-review/` | Bug hunt: Codex reviews, round after round, until nothing serious is left. |
| `skills/completeness-review/` | Walk every user step and build whatever is missing. |
| `CLAUDE-snippet.md` | Rules to add to your `~/.claude/CLAUDE.md`. |
| `install.ps1` / `install.sh` | Copy the skills into `~/.claude/skills`. |

## Prerequisites

1. **Claude Code** (desktop app or CLI), signed in.
2. **Codex**, signed in with your **ChatGPT account**, either:
   - the **Codex desktop app** (on Windows, open it once so it installs its bundled CLI), or
   - the **Codex CLI** on your PATH (`npm install -g @openai/codex`, then `codex login`).
3. **Python 3.9+** (for `task_split.py`, `usage.py` and images).
4. **Git** (for reviews of a git repo).
5. **PowerShell**: built into Windows. On macOS/Linux, install PowerShell 7 (`pwsh`) to run `codex.ps1`.
6. **Only for the API image route:** a separate OpenAI API key with a budget limit, plus `pip install openai pillow`. You don't need this for reviews or for the ChatGPT-plan image route.

## Install

Windows (PowerShell, inside this folder):

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -AddToClaudeMd
```

macOS / Linux / Git Bash:

```bash
bash install.sh --add-to-claude-md
```

- `-AddToClaudeMd` / `--add-to-claude-md` appends `CLAUDE-snippet.md` to `~/.claude/CLAUDE.md` once (re-running won't duplicate it). Leave the flag off if you'd rather paste it yourself.
- Safe to re-run. Your own `ledger.jsonl` is never touched.
- If you already have a skill with the same name (for example `deep-review`) that this kit didn't install, the installer stops without changing anything. Rename or back it up first, or use `-Force` / `--force` to overwrite it.
- **Restart Claude Code** afterwards.

Check that it works (no Codex call, no cost):

```powershell
& "$HOME/.claude/skills/ask-codex/scripts/codex.ps1" -Mode ask -Dir . -Prompt "hello" -DryRun
```

You should see `codex CLI : <path>`. If it says `NOT FOUND`, open the Codex app or install the CLI first.

## Run a review with Codex

The easy way is to ask Claude, for example:

- "Have Codex review my changes."
- "/ask-codex read this log and tell me where the error is."
- "/deep-review before we merge."

Or run it yourself in PowerShell:

```powershell
$codex = "$HOME/.claude/skills/ask-codex/scripts/codex.ps1"
& $codex -Mode review -Dir "C:\path\to\repo"                  # review uncommitted changes
& $codex -Mode review -Dir "C:\path\to\repo" -Base main       # review a branch against main
& $codex -Mode ask -Dir "C:\path\to\repo" -Prompt "Run git diff main..HEAD. Find REAL bugs only, with file:line."
```

Safety: `ask` and `review` run in a **throwaway copy** of your repo (a temporary git worktree or temp folder), so Codex can't touch your real files. Only `write` mode edits files, and you should use it only when you asked for it yourself.

## Make an image

Ask Claude something like "have Codex make an app icon, flat style, blue and white". Claude first asks which **route** to use:

- **ChatGPT plan**: uses your Codex usage, with no per-image bill. One image per run; square, wide or tall only.
- **API**: paid per image, but with exact size, quality and batches. It needs `CODEX_ASSETS_OPENAI_API_KEY`:
  1. Create a key at platform.openai.com → API keys, and set a budget limit on the project.
  2. Set it as a user environment variable yourself (Windows: Settings → System → About → Advanced system settings → Environment Variables → User variables). **Never paste the key into the chat.**
  3. Restart Claude Code, then run `python ~/.claude/skills/codex-assets/scripts/assets.py check`.

On the API route Claude shows a plan table and an **approval code**. Nothing is spent until you approve. If the plan changes, you get a new code and approve again.

## Read the task split

At the end of each task you'll see:

```
Task split: Claude 72% · Codex 28% (480,120 vs 186,400 tokens; Codex runs: 3)
```

- **Claude %**: Claude's tokens since your last message (fresh input + output, plus 10% of cache reads, since those cost far less).
- **Codex %**: the total "tokens used" by every Codex run in that task (logged in `~/.claude/skills/ask-codex/ledger.jsonl`).
- **Codex runs**: how many times Codex was called.
- The target is **about 30% Codex**, but it's **a guide, not a quota**. On a small task, 0% Codex is fine.
- It estimates the split of the work, not your plan-limit percentage. For Codex plan-limit percentages, run `python ~/.claude/skills/ask-codex/scripts/usage.py`.

Run it manually:

```powershell
python -B "$HOME/.claude/skills/ask-codex/scripts/task_split.py" --transcript "$HOME/.claude/projects/<project-folder>/<session-id>.jsonl"
```

Without `--transcript` it uses the most recently modified transcript, which may belong to another session if you have several open.

## Rules Claude follows

- Claude builds; Codex only reviews, reads and drafts.
- Claude verifies every Codex finding in the code before acting on it.
- Codex QA comes before anything is called "done".
- No secrets (passwords, API keys, tokens, private client data) in Codex prompts, because prompts go to OpenAI.
- Your approval comes before every paid image run.

## License

MIT. Free to use, copy and modify, as long as the copyright notice stays. See `LICENSE`.

## Privacy

`ledger.jsonl` is your own usage history (time, tokens and mode only, no prompt text). It's in `.gitignore`. Don't share it.
