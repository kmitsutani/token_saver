#!/usr/bin/env python3
from __future__ import annotations

from hooklib import assess_prompt, build_prompt_guidance, emit_json, extract_prompt_text, load_payload


def main() -> int:
    payload = load_payload()
    text = extract_prompt_text(payload)
    assessment = assess_prompt(text)
    if assessment.level == "allow":
        return 0

    emit_json(
        {
            "continue": True,
            "suppressOutput": True,
            "systemMessage": build_prompt_guidance(assessment, text),
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
