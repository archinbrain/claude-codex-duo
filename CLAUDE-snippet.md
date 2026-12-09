<!-- claude-codex-duo:start -->
## Claude + Codex split

- **Claude builds; Codex checks.** Use Codex (skill `ask-codex`) as reviewer, reader and drafter, never as builder. Always read the code you change yourself; Codex summaries are for context only.
- **About 30% Codex per task is a guide, not a quota.** Skip Codex on tiny tasks. Never invent Codex work just to hit the number.
- **Codex QA before "done".** Before calling any feature, fix or release done, run a Codex review of the diff and verify each finding yourself. For bigger work: `deep-review` first (Codex hunts bugs, round after round), then `completeness-review` (walk every user step, build what's missing).
- **Images through `codex-assets`.** Ask me which route (API or ChatGPT plan) before every image run, and get my explicit approval (the plan's approval code) before every paid run. Never publish or commit generated images without my OK.
- **Never send secrets** (passwords, API keys, tokens, private client data) in a Codex prompt.
- **Task split line.** At the end of every finished task, run `python -B ~/.claude/skills/ask-codex/scripts/task_split.py --transcript <this session's transcript>` and add its last line, `Task split: Claude X% · Codex Y%`, plus the number of Codex runs.
<!-- claude-codex-duo:end -->
