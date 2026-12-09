"""Make ONE image with Codex's built-in image tool on your ChatGPT plan (no API key, no per-image bill).

Usage: python -B plan_image.py --prompt "<what the image shows>" --out <folder> [--shape square|wide|tall] [--name file.png] [--image in.jpg]
(--image: edit or use a photo as reference)
codex exec runs in a read-only sandbox in an empty temp folder and asks Codex's image tool for exactly one image. Only the
PNG that Codex names in its reply AND that was created after this run started (inside ~/.codex/generated_images) is
copied to --out. Old or unnamed files are rejected, so you never get a stale image by mistake.
Plan usage only; still ask the user which route (API or plan) before each image run.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

PROMPT = """Use your built-in image generation tool to make exactly ONE image. Do not write code and do not run commands.

Shape: {shape}
What the image shows: {prompt}

When the image is saved, reply with only the full path of the saved file. If you cannot make the image, reply with one
sentence that starts with CANNOT: and gives the reason."""
SHAPES = {"square": "square", "wide": "wide landscape (about 3:2)", "tall": "tall portrait (about 2:3)"}
SAVED = re.compile(r"(?:[A-Za-z]:[\\/]|/)[^\n`\"<>|]*?\.png", re.I)
LEDGER = Path.home() / ".claude" / "skills" / "ask-codex" / "ledger.jsonl"


def codex_exe():
    local = os.environ.get("LOCALAPPDATA")
    if local:
        base = Path(local) / "OpenAI" / "Codex" / "bin"
        if base.is_dir():
            found = sorted(base.rglob("codex.exe"), key=lambda p: p.stat().st_mtime, reverse=True)
            if found:
                return str(found[0])
    exe = shutil.which("codex")
    if not exe:
        sys.exit("Codex CLI not found. Install the Codex app (open it once) or the codex CLI, then sign in.")
    return exe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shape", default="square", choices=sorted(SHAPES))
    ap.add_argument("--name", default="")
    ap.add_argument("--image", action="append", default=[], help="input photo(s) to edit/use as reference (passed to codex exec)")
    a = ap.parse_args()
    folder = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "generated_images"
    started = time.time() - 1
    with tempfile.TemporaryDirectory(prefix="codex-duo-image-") as work:
        imgs = [f"--image={Path(i).resolve()}" for i in a.image]   # -i is greedy (would take the prompt as a file)
        text = PROMPT.format(shape=SHAPES[a.shape], prompt=a.prompt)
        if a.image:
            text = text.replace("make exactly ONE image.", "make exactly ONE image, editing the attached photo as described.")
        r = subprocess.run([codex_exe(), "exec", "--sandbox", "read-only", "--skip-git-repo-check", *imgs, text],
                           cwd=work, input="", capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    reply = (r.stdout or "").strip()
    tokens = 0
    lines = (r.stderr or "").splitlines()
    for i in range(len(lines) - 2, -1, -1):
        if lines[i].strip() == "tokens used":
            tokens = int(re.sub(r"\D", "", lines[i + 1]) or 0)
            break
    try:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with LEDGER.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "tokens": tokens, "mode": "image-plan"}) + "\n")
    except OSError:
        pass
    named = {Path(m).resolve() for m in SAVED.findall(reply)}
    fresh = [p for p in (folder.rglob("*.png") if folder.is_dir() else []) if p.stat().st_mtime >= started]
    picked = [p for p in fresh if p.resolve() in named]
    if not picked:
        why = reply.splitlines()[0][:200] if reply else "Codex gave no reply"
        print(json.dumps({"ok": False, "reason": why, "fresh_files": len(fresh), "tokens": tokens}))
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = Path(a.name).name if a.name else picked[0].name   # plain file name only: never write outside --out
    if not name.lower().endswith(".png"):
        name += ".png"
    dest = out / name
    shutil.copy2(picked[0], dest)
    print(json.dumps({"ok": True, "file": str(dest), "bytes": dest.stat().st_size, "tokens": tokens, "route": "chatgpt-plan"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
