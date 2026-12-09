"""Claude vs Codex share of tokens for the current task.

Usage: python -B task_split.py [--since ISO8601] [--transcript PATH] [--ledger PATH]
- Task start defaults to the timestamp of the last real user message in the Claude transcript.
- Claude tokens: input + cache-creation + output + 10% of cache-read for each unique assistant message since then
  (Claude Code transcript, default = most recently modified *.jsonl under ~/.claude/projects).
- Codex tokens: sum of "tokens used" from ledger.jsonl entries written by codex.ps1 / plan_image.py since then.
Prints one JSON line plus a ready-made sentence. This is an estimate of work split, not plan-limit percent.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent / "ledger.jsonl"


def parse_ts(value):
    ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def latest_transcript():
    files = list((Path.home() / ".claude" / "projects").glob("*/*.jsonl"))
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def is_human(record):
    if record.get("type") != "user" or record.get("isMeta") or record.get("isSidechain"):
        return False
    content = (record.get("message") or {}).get("content")
    if isinstance(content, str):
        return bool(content.strip()) and not content.lstrip().startswith("<")
    if isinstance(content, list):
        return any(c.get("type") == "text" and c.get("text", "").strip() and not c["text"].lstrip().startswith("<")
                   for c in content if isinstance(c, dict)) and not any(
                   isinstance(c, dict) and c.get("type") == "tool_result" for c in content)
    return False


def main():
    ap = argparse.ArgumentParser(description="Claude vs Codex token split for the current task.")
    ap.add_argument("--since", help="task start (ISO 8601); default = last real user message")
    ap.add_argument("--transcript", help="Claude Code transcript .jsonl; default = most recently modified")
    ap.add_argument("--ledger", help="Codex run ledger; default = ask-codex/ledger.jsonl")
    args = ap.parse_args()
    transcript = Path(args.transcript) if args.transcript else latest_transcript()
    if not transcript or not transcript.is_file():
        print(f"Transcript not found: {transcript or '~/.claude/projects/*/*.jsonl'}", file=sys.stderr)
        return 2
    ledger = Path(args.ledger) if args.ledger else LEDGER
    records = []
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            records.append(json.loads(line))
        except ValueError:
            pass
    since = parse_ts(args.since) if args.since else None
    if since is None:
        humans = [r for r in records if is_human(r) and r.get("timestamp")]
        stamped = [r for r in records if r.get("timestamp")]
        # No typed user message (e.g. a session started by another session): count from the transcript's start.
        since = (parse_ts(humans[-1]["timestamp"]) if humans
                 else parse_ts(stamped[0]["timestamp"]) if stamped else datetime.min.replace(tzinfo=timezone.utc))
    seen, claude = set(), 0
    for r in records:
        msg = r.get("message") or {}
        usage = msg.get("usage") if isinstance(msg, dict) else None
        if not usage or not r.get("timestamp") or parse_ts(r["timestamp"]) < since:
            continue
        key = msg.get("id") or r.get("uuid")
        if key in seen:
            continue
        seen.add(key)
        # Cache reads (re-reading the long conversation) are weighted at 10%, as they cost about a tenth of fresh input.
        claude += (int(usage.get("input_tokens") or 0) + int(usage.get("cache_creation_input_tokens") or 0)
                   + int(usage.get("output_tokens") or 0) + int(usage.get("cache_read_input_tokens") or 0) // 10)
    codex, runs = 0, 0
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
                at = parse_ts(e["ts"])
            except (ValueError, KeyError, TypeError):
                continue
            if at >= since:
                codex += int(e.get("tokens") or 0)
                runs += 1
    total = claude + codex
    cp = round(100 * claude / total) if total else 0
    xp = 100 - cp if total else 0
    out = {"since": since.isoformat(), "claude_tokens": claude, "codex_tokens": codex, "codex_runs": runs,
           "claude_pct": cp, "codex_pct": xp}
    print(json.dumps(out))
    print(f"Task split: Claude {cp}% · Codex {xp}% ({claude:,} vs {codex:,} tokens; Codex runs: {runs})")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
