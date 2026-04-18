#!/usr/bin/env python3
from __future__ import annotations

from repo_helpers import (
    classify_symbol_lines,
    emit,
    load_query_payload,
    parse_common_args,
    resolve_cwd,
    run_rg,
)


def main() -> int:
    args = parse_common_args("Find compact definition and usage candidates for a symbol.")
    payload = load_query_payload()
    symbol = args.symbol or payload.get("symbol") or args.query or payload.get("query")
    cwd = resolve_cwd(args.cwd, payload)
    lines = run_rg(["-n", "-S", "-m", "20", symbol], cwd) if symbol else []
    defs, refs = classify_symbol_lines(lines, symbol) if symbol else ([], [])
    emit(
        {
            "summary": (
                f"Collected definition and usage candidates for symbol `{symbol}`."
                if symbol
                else "No symbol was provided."
            ),
            "top_candidates": defs[: args.limit] or refs[: args.limit],
            "next_reads": [item["path"] for item in (defs[:2] + refs[:1])],
            "confidence": "high" if defs else ("medium" if refs else "low"),
            "definitions": defs[: args.limit],
            "references": refs[: args.limit],
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
