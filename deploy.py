#!/usr/bin/env python3
"""Deploy token_saver into ~/.claude, merging with existing settings.

Sources from .apm/ (APM package layout):
  .apm/instructions/ → ~/.claude/instructions/
  .apm/skills/       → ~/.claude/skills/
  .apm/hooks/        → ~/.claude/tools/
  .claude/settings.json (hooks merged, paths rewritten to absolute)
"""

import argparse
import json
import shutil
import sys
from pathlib import Path


def deep_merge(dst: dict, src: dict) -> dict:
    """Merge src into dst. Lists extended (deduped by JSON repr). Dicts recurse."""
    for key, src_val in src.items():
        if key not in dst:
            dst[key] = src_val
        elif isinstance(dst[key], dict) and isinstance(src_val, dict):
            deep_merge(dst[key], src_val)
        elif isinstance(dst[key], list) and isinstance(src_val, list):
            existing = {json.dumps(i, sort_keys=True) for i in dst[key]}
            for item in src_val:
                r = json.dumps(item, sort_keys=True)
                if r not in existing:
                    dst[key].append(item)
                    existing.add(r)
        else:
            dst[key] = src_val
    return dst


def rewrite_paths(obj, target_dir: str):
    """Replace $CLAUDE_PROJECT_DIR/.apm/hooks with absolute target/tools path."""
    if isinstance(obj, dict):
        return {k: rewrite_paths(v, target_dir) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rewrite_paths(v, target_dir) for v in obj]
    if isinstance(obj, str):
        tools = str(Path(target_dir) / "tools")
        return (
            obj.replace('"$CLAUDE_PROJECT_DIR"/.apm/hooks', f'"{tools}"')
               .replace("$CLAUDE_PROJECT_DIR/.apm/hooks", tools)
        )
    return obj


def merge_settings(src_settings: Path, dst_settings: Path, target_dir: str, dry_run: bool):
    src = json.loads(src_settings.read_text())
    src = rewrite_paths(src, target_dir)

    dst = json.loads(dst_settings.read_text()) if dst_settings.exists() else {}
    merged = deep_merge(dst, src)

    print(f"  merge  {dst_settings}")
    if not dry_run:
        dst_settings.parent.mkdir(parents=True, exist_ok=True)
        dst_settings.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n")


def copy_dir(src_dir: Path, dst_dir: Path, dry_run: bool):
    for src_path in src_dir.rglob("*"):
        if src_path.name == "__pycache__" or ".pyc" in src_path.name:
            continue
        rel = src_path.relative_to(src_dir)
        dst_path = dst_dir / rel
        if src_path.is_dir():
            if not dry_run:
                dst_path.mkdir(parents=True, exist_ok=True)
        else:
            print(f"  copy   {dst_path}")
            if not dry_run:
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_path, dst_path)


def main():
    parser = argparse.ArgumentParser(description="Deploy token_saver to ~/.claude")
    parser.add_argument("--source", default=str(Path(__file__).parent),
                        help="Repo root (default: script dir)")
    parser.add_argument("--target", default=str(Path.home() / ".claude"),
                        help="Claude config dir (default: ~/.claude)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    src = Path(args.source).resolve()
    dst = Path(args.target).resolve()

    if args.dry_run:
        print("[dry-run] no files will be written\n")

    # settings.json (hooks registration)
    src_settings = src / ".claude" / "settings.json"
    if src_settings.exists():
        merge_settings(src_settings, dst / "settings.json", str(dst), args.dry_run)

    # instructions → ~/.claude/instructions/
    src_instructions = src / ".apm" / "instructions"
    if src_instructions.exists():
        copy_dir(src_instructions, dst / "instructions", args.dry_run)

    # skills → ~/.claude/skills/
    src_skills = src / ".apm" / "skills"
    if src_skills.exists():
        copy_dir(src_skills, dst / "skills", args.dry_run)

    # hooks → ~/.claude/tools/
    src_hooks = src / ".apm" / "hooks"
    if src_hooks.exists():
        copy_dir(src_hooks, dst / "tools", args.dry_run)

    print("\nDone." if not args.dry_run else "\n[dry-run] Done.")


if __name__ == "__main__":
    main()
