"""Find the Codex CLI: the one bundled with the Codex desktop app on Windows, else a `codex` on PATH."""
import os
import shutil
from pathlib import Path


def codex_exe():
    local = os.environ.get("LOCALAPPDATA")
    if local:
        base = Path(local) / "OpenAI" / "Codex" / "bin"
        if base.is_dir():
            found = sorted(base.rglob("codex.exe"), key=lambda p: p.stat().st_mtime, reverse=True)
            if found:
                return str(found[0])
    return shutil.which("codex")
