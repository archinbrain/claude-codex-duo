# Claude + Codex Duo

Starter kit para sa setup na **Claude ang builder, Codex ang checker**:

- **Claude Code** ang gumagawa ng code at nagde-decide.
- **Codex** (gamit ang ChatGPT plan mo) ang nagre-review, nagbabasa ng malalaking diff/log, nagdra-draft, at gumagawa ng images.
- Sa dulo ng bawat task, may isang line na nagsasabi kung ilang % ang ginawa ni Claude at ilang % ni Codex:
  `Task split: Claude 72% · Codex 28% (480,120 vs 186,400 tokens; Codex runs: 3)`

Walang API key o personal na data sa kit na ito. Ikaw ang maglalagay ng sarili mong login at (optional) image key.

## Ano ang laman

| Path | Para saan |
| --- | --- |
| `skills/ask-codex/` | Tawagin si Codex mula sa Claude: `ask`, `review`, `write`. Kasama ang `task_split.py` at `usage.py`. |
| `skills/codex-assets/` | Gumawa ng images/icons gamit si Codex, may approval bago gumastos. |
| `skills/deep-review/` | Bug hunt: si Codex ang reviewer, paulit-ulit hanggang walang seryosong bug. |
| `skills/completeness-review/` | Lakarin ang bawat user step at buuin ang kulang. |
| `CLAUDE-snippet.md` | Rules na idadagdag mo sa `~/.claude/CLAUDE.md`. |
| `install.ps1` / `install.sh` | Kinokopya ang skills sa `~/.claude/skills`. |

## Prerequisites

1. **Claude Code** (desktop app o CLI), naka-sign in.
2. **Codex**, naka-sign in gamit ang **ChatGPT account** mo. Either:
   - ang **Codex desktop app** (Windows: buksan mo lang once para ma-install ang bundled CLI), o
   - ang **Codex CLI** sa PATH (`npm install -g @openai/codex`, then `codex login`).
3. **Python 3.9+** (para sa `task_split.py`, `usage.py` at images).
4. **Git** (para sa reviews sa git repo).
5. **PowerShell**: built-in na sa Windows. Sa Mac/Linux, i-install ang PowerShell 7 (`pwsh`) para sa `codex.ps1`.
6. **Para lang sa API image route:** isang hiwalay na OpenAI API key na may budget limit, plus `pip install openai pillow`. Hindi mo ito kailangan para sa reviews o sa ChatGPT-plan image route.

## Install

Windows (PowerShell, sa loob ng folder na ito):

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -AddToClaudeMd
```

Mac / Linux / Git Bash:

```bash
bash install.sh --add-to-claude-md
```

- `-AddToClaudeMd` / `--add-to-claude-md` ay nagdadagdag ng `CLAUDE-snippet.md` sa `~/.claude/CLAUDE.md` (once lang; hindi nado-doble kapag inulit). Kung ayaw mo, i-paste mo na lang manually.
- Safe i-rerun. Hindi ginagalaw ang sarili mong `ledger.jsonl`.
- Kung may existing skill ka na na kapangalan (hal. `deep-review`) na hindi galing sa kit na ito, hihinto ang installer at walang babaguhin. I-rename o i-backup mo muna, o gamitin ang `-Force` / `--force` para i-overwrite.
- **I-restart ang Claude Code** pagkatapos.

Check kung gumagana (walang Codex call, walang gastos):

```powershell
& "$HOME/.claude/skills/ask-codex/scripts/codex.ps1" -Mode ask -Dir . -Prompt "hello" -DryRun
```

Dapat may lumabas na `codex CLI : <path>`. Kung `NOT FOUND`, buksan muna ang Codex app o i-install ang CLI.

## Paano mag-review gamit si Codex

Pinakamadali: sabihin mo lang kay Claude, halimbawa:

- "ipa-review mo kay Codex yung changes ko"
- "/ask-codex basahin mo yung log na ito at sabihin kung saan ang error"
- "/deep-review bago natin i-merge"

Or ikaw mismo, sa PowerShell:

```powershell
$codex = "$HOME/.claude/skills/ask-codex/scripts/codex.ps1"
& $codex -Mode review -Dir "C:\path\to\repo"                  # review ng uncommitted changes
& $codex -Mode review -Dir "C:\path\to\repo" -Base main       # review ng branch vs main
& $codex -Mode ask -Dir "C:\path\to\repo" -Prompt "Run git diff main..HEAD. Find REAL bugs only, with file:line."
```

Safety: ang `ask` at `review` ay tumatakbo sa **throwaway copy** ng repo mo (temporary git worktree o temp copy), kaya hindi magagalaw ni Codex ang totoong files mo. Ang `write` mode lang ang nag-e-edit, at gamitin lang ito kapag ikaw mismo ang nag-utos.

## Paano gumawa ng image

Sabihin kay Claude: "magpagawa ka kay Codex ng app icon, flat style, blue at white". Tatanungin ka muna ni Claude kung anong **route**:

- **ChatGPT plan**: gamit ang Codex usage mo, walang per-image bill. Isang image per run; square/wide/tall lang.
- **API**: may bayad per image, pero exact size, quality at batch. Kailangan ng `CODEX_ASSETS_OPENAI_API_KEY`:
  1. Gumawa ng key sa platform.openai.com → API keys. Lagyan ng budget limit ang project.
  2. I-set as user environment variable (Windows: Settings → System → About → Advanced system settings → Environment Variables → User variables). **Huwag i-paste ang key sa chat.**
  3. I-restart ang Claude Code, then `python ~/.claude/skills/codex-assets/scripts/assets.py check`.

Sa API route, magpapakita si Claude ng plan table at **approval code**. Walang gagastusin hangga't hindi ka nag-a-approve. Kapag binago ang plan, bagong code at bagong approval.

## Paano basahin ang task split

Sa dulo ng bawat task, ganito ang makikita mo:

```
Task split: Claude 72% · Codex 28% (480,120 vs 186,400 tokens; Codex runs: 3)
```

- **Claude %**: tokens ni Claude mula sa huling message mo (fresh input + output, plus 10% ng cache reads kasi mas mura ang mga iyon).
- **Codex %**: total na "tokens used" ng bawat Codex run sa task na iyon (naka-log sa `~/.claude/skills/ask-codex/ledger.jsonl`).
- **Codex runs**: ilang beses tinawag si Codex.
- Ang target ay **mga 30% Codex**, pero **guide lang, hindi quota**. Sa maliit na task, okay lang na 0% Codex.
- Estimate ito ng hatian ng trabaho, hindi plan-limit %. Para sa Codex plan-limit %: `python ~/.claude/skills/ask-codex/scripts/usage.py`.

Manual run:

```powershell
python -B "$HOME/.claude/skills/ask-codex/scripts/task_split.py" --transcript "$HOME/.claude/projects/<project-folder>/<session-id>.jsonl"
```

Kung walang `--transcript`, ginagamit ang pinakabagong transcript (puwedeng ibang session kung marami kang bukas).

## Rules na sinusunod ni Claude

- Claude ang builder; Codex ay reviewer/reader/drafter lang.
- Lahat ng findings ni Codex ay vine-verify muna ni Claude sa code bago kumilos.
- Codex QA muna bago sabihing "done".
- Bawal ang secrets (passwords, API keys, tokens, private client data) sa Codex prompt, kasi napupunta ito sa OpenAI.
- Approval mo muna bago ang bawat paid image run.

## License

MIT. Libre itong gamitin, kopyahin at baguhin, basta kasama ang copyright notice. Tingnan ang `LICENSE`.

## Privacy

Ang `ledger.jsonl` ay sarili mong usage history (oras, tokens, mode lang, walang prompt text). Naka-`.gitignore` ito. Huwag itong i-share.
