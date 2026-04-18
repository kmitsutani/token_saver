#!/usr/bin/env python3
from __future__ import annotations

from hooklib import (
    assess_bash_command,
    build_tool_denial_message,
    emit_json,
    extract_bash_command,
    extract_tool_name,
    load_payload,
)


def main() -> int:
    payload = load_payload()
    if extract_tool_name(payload) != "Bash":
        return 0

    command = extract_bash_command(payload)
    issues = assess_bash_command(command)
    if not issues:
        return 0

    emit_json(
        {
            "continue": True,
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": build_tool_denial_message(issues),
            },
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
