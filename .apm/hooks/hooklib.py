from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from typing import Any


MAX_PROMPT_CHARS = 2200
MAX_PROMPT_LINES = 40
MAX_OUTPUT_LINES = 12
MAX_SUBAGENT_OUTPUT_LINES = 8

PROMPT_RED_FLAGS = (
    "think step by step",
    "be exhaustive",
    "comprehensive",
    "in detail",
    "long explanation",
    "all possible",
    "every possible",
    "full code listing",
)

CODE_RESEARCH_TERMS = (
    "repo",
    "repository",
    "codebase",
    "code base",
    "where is",
    "entry point",
    "entrypoint",
    "flow",
    "handler",
    "controller",
    "service",
    "implementation",
    "defined",
    "definition",
    "used",
    "usage",
    "call path",
    "read the code",
)

WIDE_BASH_PATTERNS = [
    re.compile(r"\bfind\s+\S+\s+-type\s+f\b"),
    re.compile(r"\bgrep\s+-R\b"),
    re.compile(r"\bls\s+-R\b"),
    re.compile(r"\btree\b"),
    re.compile(r"\bcat\s+\*"),
]

ALLOWED_BASH_HINTS = [
    "Prefer `rg <pattern> path/` over recursive scans.",
    "Prefer `rg --files path/ | rg <name>` over `find` when possible.",
    "Read a few candidate files first; avoid dumping many files at once.",
]


@dataclass
class PromptAssessment:
    level: str
    reasons: list[str]


def load_payload() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    return json.loads(raw)


def emit_json(payload: dict[str, Any]) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=True)
    sys.stdout.write("\n")


def count_lines(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + 1


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(normalize_text(item) for item in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=True, sort_keys=True)
    return str(value)


def extract_prompt_text(payload: dict[str, Any]) -> str:
    candidates = [
        payload.get("prompt"),
        payload.get("user_prompt"),
        payload.get("input"),
        payload.get("message"),
        payload.get("text"),
    ]
    for candidate in candidates:
        text = normalize_text(candidate).strip()
        if text:
            return text
    for key in ("messages", "conversation", "transcript"):
        text = normalize_text(payload.get(key)).strip()
        if text:
            return text
    return ""


def assess_prompt(text: str) -> PromptAssessment:
    reasons: list[str] = []
    lowered = text.lower()
    if len(text) > MAX_PROMPT_CHARS:
        reasons.append(f"prompt length {len(text)} chars exceeds {MAX_PROMPT_CHARS}")
    if count_lines(text) > MAX_PROMPT_LINES:
        reasons.append(f"prompt line count exceeds {MAX_PROMPT_LINES}")
    matches = [flag for flag in PROMPT_RED_FLAGS if flag in lowered]
    if matches:
        reasons.append("contains verbosity triggers: " + ", ".join(matches[:3]))
    if lowered.count(" and ") >= 8 or lowered.count(" also ") >= 4:
        reasons.append("contains many chained asks")
    level = "allow"
    if reasons:
        level = "warn"
    if len(reasons) >= 3:
        level = "strong_warn"
    return PromptAssessment(level=level, reasons=reasons)


def is_code_research_prompt(text: str) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in CODE_RESEARCH_TERMS)


def build_prompt_guidance(assessment: PromptAssessment, text: str) -> str:
    base = (
        "Optimize for token efficiency. First compress the user request into goal, "
        "constraints, and success criteria. Avoid repeating the prompt. Ask at most "
        "one clarification only if it materially changes implementation. Keep the "
        "answer concise unless the user explicitly needs depth."
    )
    if is_code_research_prompt(text):
        base += (
            " For repository investigation, prefer running a local Python helper such as "
            "`python3 .claude/skills/entry-finder/scripts/repo_map.py --json` or "
            "`python3 .claude/skills/entry-finder/scripts/context_pack.py --task ... --json` "
            "before broad file scans."
        )
    if assessment.level == "strong_warn":
        return (
            base
            + " The current prompt looks broad or verbose, so remove incidental detail, "
            "avoid exhaustive enumerations, and prefer a short execution brief before action."
        )
    return base


def extract_tool_name(payload: dict[str, Any]) -> str:
    return normalize_text(payload.get("tool_name")).strip()


def extract_bash_command(payload: dict[str, Any]) -> str:
    tool_input = payload.get("tool_input", {})
    if isinstance(tool_input, dict):
        return normalize_text(tool_input.get("command")).strip()
    return ""


def assess_bash_command(command: str) -> list[str]:
    issues: list[str] = []
    if not command:
        return issues
    if len(command) > 240:
        issues.append("command is long enough that it may bundle multiple broad actions")
    if "|" in command and command.count("|") >= 2:
        issues.append("command chains multiple pipeline stages")
    for pattern in WIDE_BASH_PATTERNS:
        if pattern.search(command):
            issues.append(f"matches broad scan pattern `{pattern.pattern}`")
    if is_broad_rg(command):
        issues.append("uses `rg` without an obvious scope path or file filter")
    if "cat " in command and command.count("cat ") >= 2:
        issues.append("reads multiple files in one command")
    return issues


def is_broad_rg(command: str) -> bool:
    stripped = command.strip()
    if not stripped.startswith("rg "):
        return False
    if any(flag in stripped for flag in (" --files", " -g ", " --glob ", " --type ", " --iglob ")):
        return False
    tokens = stripped.split()
    for token in tokens[1:]:
        if token.startswith("-"):
            continue
        if token.endswith("/") or "/" in token:
            return False
    return True


def build_tool_denial_message(issues: list[str]) -> str:
    hints = " ".join(ALLOWED_BASH_HINTS)
    issue_text = "; ".join(issues[:3])
    script_hint = (
        " For repo entry discovery, prefer "
        "`python3 .claude/skills/entry-finder/scripts/repo_map.py --json` or "
        "`python3 .claude/skills/entry-finder/scripts/context_pack.py --task \"...\" --json` first."
    )
    return (
        "Blocked to reduce token-heavy exploration: "
        f"{issue_text}. {hints}{script_hint}"
    )


def build_stop_message(event_name: str) -> str:
    line_limit = MAX_SUBAGENT_OUTPUT_LINES if event_name == "SubagentStop" else MAX_OUTPUT_LINES
    return (
        "Finalize concisely. Lead with the result, mention only changed files or key findings, "
        f"and keep the response within {line_limit} lines unless the user explicitly asked for depth. "
        "Do not repeat command output or include optional follow-up ideas unless requested."
    )


def detect_project_root(cwd: str | None = None) -> str:
    current = os.path.abspath(cwd or os.getcwd())
    while True:
        if os.path.exists(os.path.join(current, ".git")) or os.path.exists(os.path.join(current, ".claude")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return os.path.abspath(cwd or os.getcwd())
        current = parent
