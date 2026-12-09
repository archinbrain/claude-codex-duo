# Install the Claude + Codex duo skills into ~/.claude/skills.
# Usage:  powershell -ExecutionPolicy Bypass -File .\install.ps1 [-AddToClaudeMd] [-Force]
#   -AddToClaudeMd  also appends CLAUDE-snippet.md to ~/.claude/CLAUDE.md (skipped if already there)
#   -Force          overwrite a same-name skill folder that this kit did not install
# Safe to re-run: kit files are updated; your own ledger.jsonl (Codex usage history) is never touched.
param([switch]$AddToClaudeMd, [switch]$Force)
$ErrorActionPreference = "Stop"
$kit = $PSScriptRoot
$claudeDir = Join-Path $HOME ".claude"
$dest = Join-Path $claudeDir "skills"
$marker = ".codex-duo"
New-Item -ItemType Directory -Force -Path $dest | Out-Null

$skills = @(Get-ChildItem -LiteralPath (Join-Path $kit "skills") -Directory)
# Refuse to overwrite someone else's skill with the same name unless -Force.
$clash = @($skills | Where-Object {
  $t = Join-Path $dest $_.Name
  (Test-Path -LiteralPath $t) -and -not (Test-Path -LiteralPath (Join-Path $t $marker))
} | ForEach-Object { $_.Name })
if ($clash.Count -and -not $Force) {
  Write-Output "These skill folders already exist and were not installed by this kit: $($clash -join ', ')"
  Write-Output "Nothing was changed. Rename or back them up, or re-run with -Force to overwrite."
  exit 1
}

foreach ($skill in $skills) {
  $target = Join-Path $dest $skill.Name
  New-Item -ItemType Directory -Force -Path $target | Out-Null
  Get-ChildItem -LiteralPath $skill.FullName -Recurse -File |
    Where-Object { $_.Name -ne "ledger.jsonl" -and $_.FullName -notmatch '[\\/]__pycache__[\\/]' } |
    ForEach-Object {
      $rel = $_.FullName.Substring($skill.FullName.Length).TrimStart('\', '/')
      $out = Join-Path $target $rel
      New-Item -ItemType Directory -Force -Path (Split-Path $out -Parent) | Out-Null
      Copy-Item -LiteralPath $_.FullName -Destination $out -Force
    }
  Set-Content -LiteralPath (Join-Path $target $marker) -Value "installed by claude-codex-duo" -Encoding ASCII
  Write-Output "installed skill: $($skill.Name) -> $target"
}

if ($AddToClaudeMd) {
  $md = Join-Path $claudeDir "CLAUDE.md"
  $utf8 = New-Object Text.UTF8Encoding $false
  $snippet = [IO.File]::ReadAllText((Join-Path $kit "CLAUDE-snippet.md"), $utf8)
  $current = if (Test-Path -LiteralPath $md) { [IO.File]::ReadAllText($md, $utf8) } else { "" }
  if ($current -match "claude-codex-duo:start") {
    Write-Output "CLAUDE.md already has the duo snippet; left it unchanged."
  } else {
    # Append only: the existing bytes of CLAUDE.md are never rewritten.
    $joiner = if ($current -and -not $current.EndsWith("`n")) { "`n`n" } elseif ($current) { "`n" } else { "" }
    [IO.File]::AppendAllText($md, $joiner + $snippet, $utf8)
    Write-Output "appended the duo snippet to $md"
  }
} else {
  Write-Output "Next: paste CLAUDE-snippet.md into $claudeDir\CLAUDE.md (or re-run with -AddToClaudeMd)."
}
Write-Output "Done. Restart Claude Code so it picks up the new skills."
