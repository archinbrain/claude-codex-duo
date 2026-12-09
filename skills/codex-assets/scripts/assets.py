"""codex-assets helper: plan, approve, generate (through Codex's own imagegen CLI), finish and QA image assets.

Commands
  check                          configuration only: key variable, openai package, Codex imagegen script, Pillow. No network.
  plan PLAN.json                 validate the plan, print the table and its approval code. No network, no cost.
  generate PLAN.json --approval CODE [--dry-run]
                                 paid: one gpt-image-2 call per asset via Codex's image_gen.py. Refuses unless CODE
                                 matches the current plan (so an edited plan needs a new approval).
  finish PLAN.json               local only: chroma-key to transparency, resize to final size, export, QA, contact sheet.

The API key comes from CODEX_ASSETS_OPENAI_API_KEY (its own restricted key and budget) and is passed only to the
child process as OPENAI_API_KEY. It is never printed, logged or written to disk.
"""
import argparse
from hashlib import sha256
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

KEY_VAR = "CODEX_ASSETS_OPENAI_API_KEY"
MODEL = "gpt-image-2"
QUALITIES = ("low", "medium", "high")
FORMATS = ("png", "webp", "jpeg")
NAME = re.compile(r"\A[a-z0-9][a-z0-9-]{0,60}\Z")
CHROMA = "#00ff00"
MAX_ASSETS = 20
CODEX_HOME = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
IMAGEGEN = CODEX_HOME / "skills" / ".system" / "imagegen" / "scripts"


class PlanError(ValueError):
    pass


def die(message, code=2):
    print("ERROR: " + message, file=sys.stderr)
    raise SystemExit(code)


def size_ok(size):
    """gpt-image-2 rules: edges multiple of 16, max edge 3840, ratio <= 3:1, 655,360..8,294,400 pixels."""
    m = re.fullmatch(r"(\d+)x(\d+)", size or "")
    if not m:
        return False, "size must look like 1024x1024"
    w, h = int(m.group(1)), int(m.group(2))
    if w % 16 or h % 16:
        return False, "both edges must be multiples of 16"
    if max(w, h) > 3840:
        return False, "max edge is 3840"
    if max(w, h) / min(w, h) > 3:
        return False, "long edge / short edge must be 3:1 or less"
    if not 655_360 <= w * h <= 8_294_400:
        return False, "total pixels must be between 655,360 and 8,294,400"
    return True, ""


def parse_dims(text):
    m = re.fullmatch(r"(\d+)x(\d+)", text or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def load_plan(path):
    path = Path(path).resolve()
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise PlanError(f"cannot read plan: {error}") from None
    if not isinstance(plan, dict) or not isinstance(plan.get("assets"), list) or not plan["assets"]:
        raise PlanError("plan needs a non-empty assets list")
    if len(plan["assets"]) > MAX_ASSETS:
        raise PlanError(f"at most {MAX_ASSETS} assets per approval")
    out_dir = plan.get("out_dir")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise PlanError("plan needs out_dir (where raw and final files go)")
    seen = set()
    for i, a in enumerate(plan["assets"], 1):
        if not isinstance(a, dict):
            raise PlanError(f"asset {i} must be an object")
        name = a.get("name", "")
        if not NAME.match(name) or name in seen:
            raise PlanError(f"asset {i}: name must be unique, lowercase letters, digits and dashes")
        seen.add(name)
        if not isinstance(a.get("prompt"), str) or len(a["prompt"].strip()) < 20:
            raise PlanError(f"{name}: prompt is missing or too short")
        ok, why = size_ok(a.get("generate_size", "1024x1024"))
        if not ok:
            raise PlanError(f"{name}: generate_size {why}")
        if a.get("quality", "medium") not in QUALITIES:
            raise PlanError(f"{name}: quality must be one of {', '.join(QUALITIES)}")
        if a.get("format", "png") not in FORMATS:
            raise PlanError(f"{name}: format must be one of {', '.join(FORMATS)}")
        if a.get("transparent") and a.get("format", "png") == "jpeg":
            raise PlanError(f"{name}: transparent assets need png or webp")
        if a.get("final_size") and not parse_dims(a["final_size"]):
            raise PlanError(f"{name}: final_size must look like 256x256")
        if a.get("max_kb") is not None and (not isinstance(a["max_kb"], int) or a["max_kb"] <= 0):
            raise PlanError(f"{name}: max_kb must be a positive whole number")
    return plan, path


def approval_code(plan):
    canonical = json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()[:10]


def full_prompt(plan, a):
    parts = [plan.get("style", "").strip(), a["prompt"].strip()]
    if a.get("transparent"):
        parts.append(f"Place the subject on a perfectly flat, uniform pure green {CHROMA} background with no gradient, "
                     "shadow, texture or green anywhere in the subject, so the background can be removed cleanly.")
    if plan.get("avoid"):
        parts.append("Avoid: " + plan["avoid"].strip())
    return "\n\n".join(p for p in parts if p)


def cmd_check(_args):
    report = {
        "key_variable": KEY_VAR,
        "key_set": bool(os.environ.get(KEY_VAR)),
        "openai_package": False,
        "codex_imagegen": (IMAGEGEN / "image_gen.py").is_file(),
        "chroma_key_tool": (IMAGEGEN / "remove_chroma_key.py").is_file(),
        "pillow": False,
    }
    try:
        import openai  # noqa: F401
        report["openai_package"] = True
    except ImportError:
        pass
    try:
        import PIL  # noqa: F401
        report["pillow"] = True
    except ImportError:
        pass
    print(json.dumps(report, indent=1))
    ready = all(report[k] for k in ("key_set", "openai_package", "codex_imagegen", "chroma_key_tool", "pillow"))
    print("ready for paid generation" if ready else "not ready for paid generation (plan and dry runs still work)")
    return 0 if ready else 1


def cmd_plan(args):
    try:
        plan, _ = load_plan(args.plan)
    except PlanError as error:
        die(str(error))
    rows = []
    for a in plan["assets"]:
        rows.append(f"| {a['name']} | {a.get('purpose', '')} | {a.get('generate_size', '1024x1024')} -> {a.get('final_size', 'same')} | "
                    f"{a.get('quality', 'medium')} | {'yes' if a.get('transparent') else 'no'} | {a.get('format', 'png')} |")
    q = {}
    for a in plan["assets"]:
        q[a.get("quality", "medium")] = q.get(a.get("quality", "medium"), 0) + 1
    print(f"Plan: {plan.get('title', 'assets')}  ->  {plan['out_dir']}")
    print("| Asset | Purpose | Generate -> final | Quality | Transparent | Format |")
    print("| --- | --- | --- | --- | --- | --- |")
    print("\n".join(rows))
    print(f"\nPaid calls if approved: {len(plan['assets'])} x {MODEL} image generation "
          f"({', '.join(f'{n} {k}' for k, n in sorted(q.items()))}). Billed to the OpenAI project behind {KEY_VAR}; "
          "check the price on the OpenAI pricing page before approving.")
    print(f"APPROVAL CODE: {approval_code(plan)}")
    return 0


def cmd_generate(args):
    try:
        plan, plan_path = load_plan(args.plan)
    except PlanError as error:
        die(str(error))
    code = approval_code(plan)
    if args.approval != code:
        die(f"approval code does not match this plan (expected the code printed by 'plan' for the current file). "
            "Show the plan to the user again and get a new approval.")
    script = IMAGEGEN / "image_gen.py"
    if not script.is_file():
        die(f"Codex imagegen script not found at {script}")
    key = os.environ.get(KEY_VAR, "")
    if not key and not args.dry_run:
        die(f"{KEY_VAR} is not set. Set it as a user environment variable yourself and restart Claude Code; never paste it in chat.")
    out = Path(plan["out_dir"]).expanduser().resolve()
    raw = out / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    log_path = out / "run-log.jsonl"
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    if key:
        env["OPENAI_API_KEY"] = key
    done = []
    for a in plan["assets"]:
        target = raw / f"{a['name']}.png"
        if target.exists() and not args.dry_run:
            print(f"skip {a['name']}: {target} exists (delete it to regenerate)")
            continue
        cmd = [sys.executable, str(script), "generate", "--model", MODEL, "--prompt", full_prompt(plan, a),
               "--size", a.get("generate_size", "1024x1024"), "--quality", a.get("quality", "medium"),
               "--output-format", "png", "--out", str(target), "--no-augment"]
        if args.dry_run:
            cmd.append("--dry-run")
        started = time.time()
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        entry = {"asset": a["name"], "dry_run": args.dry_run, "exit": result.returncode, "seconds": round(time.time() - started, 1),
                 "plan": plan_path.name, "approval": code, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry) + "\n")
        tail = (result.stderr or result.stdout).strip().replace(key, "***") if key else (result.stderr or result.stdout).strip()
        if result.returncode:
            print(f"FAILED {a['name']} (exit {result.returncode}): {tail[-600:]}")
            print("Stopped. Assets already generated are kept; nothing was retried.")
            return 1
        done.append(a["name"])
        print(f"{'dry-run ok' if args.dry_run else 'generated'} {a['name']}" + (f"\n{tail[-400:]}" if args.dry_run else f" -> {target}"))
    print(f"\n{len(done)} of {len(plan['assets'])} {'checked (no cost)' if args.dry_run else 'generated'}. Log: {log_path}")
    return 0


def _resize(img, final):
    from PIL import Image
    w, h = final
    src_ratio, dst_ratio = img.width / img.height, w / h
    if abs(src_ratio - dst_ratio) > 0.01:  # cover: crop the middle to the target ratio
        if src_ratio > dst_ratio:
            nw = int(img.height * dst_ratio)
            left = (img.width - nw) // 2
            img = img.crop((left, 0, left + nw, img.height))
        else:
            nh = int(img.width / dst_ratio)
            top = (img.height - nh) // 2
            img = img.crop((0, top, img.width, top + nh))
    return img.resize((w, h), Image.LANCZOS)


def cmd_finish(args):
    from PIL import Image
    try:
        plan, _ = load_plan(args.plan)
    except PlanError as error:
        die(str(error))
    out = Path(plan["out_dir"]).expanduser().resolve()
    raw, final_dir = out / "raw", out / "final"
    final_dir.mkdir(parents=True, exist_ok=True)
    qa, cards = [], []
    for a in plan["assets"]:
        src = raw / f"{a['name']}.png"
        item = {"asset": a["name"], "ok": False, "notes": []}
        if not src.is_file():
            item["notes"].append("not generated yet")
            qa.append(item)
            continue
        work = src
        if a.get("transparent"):
            keyed = raw / f"{a['name']}.alpha.png"
            r = subprocess.run([sys.executable, str(IMAGEGEN / "remove_chroma_key.py"), "--input", str(src), "--out", str(keyed),
                                "--auto-key", "border", "--soft-matte", "--spill-cleanup"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            if r.returncode:
                item["notes"].append("background removal failed: " + (r.stderr or r.stdout).strip()[-300:])
                qa.append(item)
                continue
            work = keyed
        img = Image.open(work)
        img = img.convert("RGBA") if a.get("transparent") else img.convert("RGB")
        if a.get("final_size"):
            img = _resize(img, parse_dims(a["final_size"]))
        fmt = a.get("format", "png")
        dest = final_dir / f"{a['name']}.{ 'jpg' if fmt == 'jpeg' else fmt}"
        save = {"optimize": True} if fmt == "png" else {"quality": 88, "method": 6} if fmt == "webp" else {"quality": 88, "optimize": True}
        img.save(dest, fmt.upper() if fmt != "jpeg" else "JPEG", **save)
        kb = round(dest.stat().st_size / 1024, 1)
        item.update(file=str(dest), size=f"{img.width}x{img.height}", kb=kb)
        if a.get("final_size") and (img.width, img.height) != parse_dims(a["final_size"]):
            item["notes"].append("final size mismatch")
        if a.get("transparent"):
            alpha = img.getchannel("A")
            corners = [alpha.getpixel(p) for p in ((0, 0), (img.width - 1, 0), (0, img.height - 1), (img.width - 1, img.height - 1))]
            if max(corners) > 10:
                item["notes"].append("corners are not transparent")
            lo, hi = alpha.getextrema()
            if hi < 200:
                item["notes"].append("subject looks too transparent")
        if a.get("max_kb") and kb > a["max_kb"]:
            item["notes"].append(f"file is {kb} KB, over {a['max_kb']} KB")
        item["ok"] = not item["notes"]
        qa.append(item)
        cards.append((a, dest.name))
    (out / "qa.json").write_text(json.dumps(qa, indent=1), encoding="utf-8")
    sheet = ["<!doctype html><meta charset='utf-8'><title>Asset contact sheet</title>",
             "<style>body{font:14px Segoe UI,sans-serif;margin:20px;background:#f4f6fb;color:#151a33}.row{display:flex;gap:16px;flex-wrap:wrap;margin:0 0 24px}"
             ".card{border:1px solid #d9deec;border-radius:12px;overflow:hidden;width:360px}.pair{display:grid;grid-template-columns:1fr 1fr}"
             ".pair div{display:grid;place-items:center;min-height:160px;padding:8px}.dark{background:#070815}.light{background:#fff}"
             ".pair img{max-width:100%;max-height:150px}.cap{padding:8px 10px;background:#fff}</style>",
             f"<h1>{html.escape(plan.get('title', 'Assets'))}</h1><div class='row'>"]
    for a, fname in cards:
        q = next(i for i in qa if i["asset"] == a["name"])
        sheet.append(f"<div class='card'><div class='pair'><div class='dark'><img src='final/{html.escape(fname)}' alt=''></div>"
                     f"<div class='light'><img src='final/{html.escape(fname)}' alt=''></div></div>"
                     f"<div class='cap'><b>{html.escape(a['name'])}</b> {html.escape(q.get('size', ''))}, {q.get('kb', '')} KB, "
                     f"{'OK' if q['ok'] else 'CHECK: ' + html.escape('; '.join(q['notes']))}</div></div>")
    sheet.append("</div>")
    (out / "contact-sheet.html").write_text("\n".join(sheet), encoding="utf-8")
    good = sum(1 for i in qa if i["ok"])
    print(json.dumps(qa, indent=1))
    print(f"\n{good} of {len(qa)} assets pass QA. Contact sheet: {out / 'contact-sheet.html'}")
    return 0 if good == len(qa) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("plan"); p.add_argument("plan")
    g = sub.add_parser("generate"); g.add_argument("plan"); g.add_argument("--approval", required=True); g.add_argument("--dry-run", action="store_true")
    f = sub.add_parser("finish"); f.add_argument("plan")
    args = parser.parse_args()
    raise SystemExit({"check": cmd_check, "plan": cmd_plan, "generate": cmd_generate, "finish": cmd_finish}[args.cmd](args))


if __name__ == "__main__":
    main()
