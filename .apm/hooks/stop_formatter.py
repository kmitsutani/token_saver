#!/usr/bin/env python3
from __future__ import annotations

from hooklib import build_stop_message, emit_json, load_payload, normalize_text


def main() -> int:
    payload = load_payload()
    event_name = normalize_text(payload.get("hook_event_name")) or normalize_text(payload.get("event_name")) or "Stop"
    emit_json(
        {
            "continue": True,
            "suppressOutput": True,
            "systemMessage": build_stop_message(event_name),
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
