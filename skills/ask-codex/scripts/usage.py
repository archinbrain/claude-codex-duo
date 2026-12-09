"""Print Codex (ChatGPT plan) usage percentages via the local Codex app-server. Read-only; no prompt, no model call.

Usage: python -B usage.py      -> JSON: {"codex": [{"window": "...", "used_percent": N, "resets_at": ...}, ...]}
Only the read methods initialize / account/rateLimits/read are sent.
"""
import json
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from codex_path import codex_exe  # noqa: E402


def main():
    exe = codex_exe()
    if not exe:
        print(json.dumps({"codex": "unavailable: Codex app/CLI not installed"})); return 1
    proc = subprocess.Popen([exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    def send(obj):
        proc.stdin.write(json.dumps(obj) + "\n"); proc.stdin.flush()
    def wait(rid):
        for line in proc.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if msg.get("id") == rid:
                return msg
        return {}
    timer = threading.Timer(30, proc.kill)   # never hang if the app-server stays silent
    timer.start()
    try:
        send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "codex_duo_usage", "title": "Codex usage", "version": "1"}}})
        wait(1)
        send({"method": "initialized", "params": {}})
        send({"id": 2, "method": "account/rateLimits/read", "params": {}})
        result = wait(2).get("result") or {}
    except (OSError, ValueError):
        result = {}
    finally:
        timer.cancel()
        proc.kill()
        proc.wait()
    buckets = []
    sources = result.get("rateLimitsByLimitId") or ({"default": result["rateLimits"]} if result.get("rateLimits") else {})
    for limit_id, limits in sources.items():
        for key in ("primary", "secondary"):
            window = (limits or {}).get(key)
            if isinstance(window, dict) and window.get("usedPercent") is not None:
                minutes = window.get("windowDurationMins")
                label = {300: "5-hour", 10080: "weekly"}.get(minutes, f"{minutes} min" if minutes else key)
                buckets.append({"limit": limits.get("limitName") or limit_id, "window": label,
                                "used_percent": window["usedPercent"], "resets_at": window.get("resetsAt")})
    print(json.dumps({"codex": buckets or "unavailable: no rate-limit data (sign in to the Codex app?)"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
