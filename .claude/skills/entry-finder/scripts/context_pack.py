#!/usr/bin/env python3
from __future__ import annotations

from repo_helpers import (
    build_candidates,
    emit,
    extract_task_terms,
    load_query_payload,
    parse_common_args,
    resolve_cwd,
)


def main() -> int:
    args = parse_common_args("Find the smallest set of files to read for a repository task.")
    payload = load_query_payload()
    task = args.task or payload.get("task") or payload.get("query") or args.query
    cwd = resolve_cwd(args.cwd, payload)
    candidates = build_candidates(cwd, task, limit=args.limit)
    terms = extract_task_terms(task)
    emit(
        {
            "summary": (
                f"Ranked candidate files for task `{task}` using path and content heuristics."
                if task
                else "No task text was provided, so ranking confidence is low."
            ),
            "top_candidates": candidates,
            "next_reads": [item["path"] for item in candidates[:3]],
            "confidence": "low" if not task else ("high" if candidates and candidates[0]["score"] >= 8 else "medium"),
            "task_terms": terms,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
