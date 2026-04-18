#!/usr/bin/env python3
from __future__ import annotations

from repo_helpers import (
    emit,
    entrypoint_candidates,
    list_repo_files,
    load_query_payload,
    parse_common_args,
    resolve_cwd,
    top_directories,
    top_extensions,
)


def main() -> int:
    args = parse_common_args("Compress repository structure into a small JSON map.")
    payload = load_query_payload()
    cwd = resolve_cwd(args.cwd, payload)
    files = list_repo_files(cwd)
    ext_summary = top_extensions(files)
    dir_summary = top_directories(files)
    entrypoints = entrypoint_candidates(files)
    summary = (
        f"Scanned {len(files)} files. Top directories: "
        + ", ".join(item["path"] for item in dir_summary[:3])
        + "."
    ) if files else "Repository looks empty or no files were discovered."
    emit(
        {
            "summary": summary,
            "top_candidates": entrypoints[: args.limit],
            "next_reads": [item["path"] for item in entrypoints[:3]],
            "confidence": "medium" if entrypoints else "low",
            "repo_stats": {
                "file_count": len(files),
                "top_extensions": ext_summary,
                "top_directories": dir_summary,
            },
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
