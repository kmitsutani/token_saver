from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any


IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".next",
    ".turbo",
    "coverage",
}

IGNORED_SUFFIXES = {".pyc", ".pyo", ".so", ".dll", ".dylib"}

TEXT_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".scala",
    ".rb", ".php", ".cs", ".cpp", ".cc", ".c", ".h", ".hpp", ".m", ".swift",
    ".html", ".css", ".scss", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    ".md", ".sql", ".sh", ".bash", ".zsh",
}

ENTRYPOINT_TOKENS = (
    "main", "app", "index", "server", "cli", "router", "route", "handler",
    "controller", "service", "api", "application", "entry", "bootstrap",
)

TASK_STOPWORDS = {
    "the", "and", "for", "with", "from", "into", "that", "this", "there",
    "which", "when", "what", "where", "how", "find", "show", "read", "trace",
    "look", "code", "repo", "repository", "codebase", "flow", "point",
}

DEF_PATTERNS = [
    re.compile(r"^\s*def\s+{symbol}\b"),
    re.compile(r"^\s*class\s+{symbol}\b"),
    re.compile(r"^\s*function\s+{symbol}\b"),
    re.compile(r"^\s*(const|let|var)\s+{symbol}\b"),
    re.compile(r"^\s*export\s+(async\s+)?function\s+{symbol}\b"),
    re.compile(r"^\s*export\s+(class|const)\s+{symbol}\b"),
    re.compile(r"^\s*fn\s+{symbol}\b"),
    re.compile(r"^\s*struct\s+{symbol}\b"),
    re.compile(r"^\s*interface\s+{symbol}\b"),
    re.compile(r"^\s*type\s+{symbol}\b"),
]


def input_stream() -> str:
    import sys

    return sys.stdin.read()


def load_query_payload() -> dict[str, Any]:
    try:
        raw = input_stream()
    except EOFError:
        raw = ""
    if raw.strip():
        return json.loads(raw)
    return {}


def emit(payload: dict[str, Any]) -> None:
    import sys

    json.dump(payload, sys.stdout, ensure_ascii=True, indent=2)
    sys.stdout.write("\n")


def parse_common_args(description: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--cwd", default=None)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--task", default="")
    parser.add_argument("--symbol", default="")
    parser.add_argument("--query", default="")
    return parser.parse_args()


def detect_project_root(cwd: str | None = None) -> str:
    current = os.path.abspath(cwd or os.getcwd())
    while True:
        if os.path.exists(os.path.join(current, ".git")) or os.path.exists(os.path.join(current, ".claude")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return os.path.abspath(cwd or os.getcwd())
        current = parent


def resolve_cwd(cli_cwd: str | None, payload: dict[str, Any]) -> str:
    return detect_project_root(cli_cwd or payload.get("cwd") or os.getcwd())


def run_rg(args: list[str], cwd: str) -> list[str]:
    try:
        proc = subprocess.run(
            ["rg", *args],
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        return []
    if proc.returncode not in (0, 1):
        return []
    return [line for line in proc.stdout.splitlines() if line.strip()]


def list_repo_files(cwd: str) -> list[str]:
    lines = run_rg(["--files", "--hidden"], cwd)
    if lines:
        filtered = []
        for path in lines:
            parts = Path(path).parts
            if any(part in IGNORED_DIRS for part in parts):
                continue
            if Path(path).suffix.lower() in IGNORED_SUFFIXES:
                continue
            filtered.append(path)
        return filtered

    files: list[str] = []
    root = Path(cwd)
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in IGNORED_SUFFIXES:
            continue
        files.append(str(path.relative_to(root)))
    return sorted(files)


def is_text_like(path: str) -> bool:
    suffix = Path(path).suffix.lower()
    return suffix in TEXT_EXTENSIONS or suffix == ""


def top_extensions(paths: list[str], limit: int = 6) -> list[dict[str, Any]]:
    counter = Counter(Path(path).suffix.lower() or "<none>" for path in paths)
    return [{"ext": ext, "count": count} for ext, count in counter.most_common(limit)]


def top_directories(paths: list[str], limit: int = 6) -> list[dict[str, Any]]:
    counter = Counter(Path(path).parts[0] if len(Path(path).parts) > 1 else "." for path in paths)
    return [{"path": name, "count": count} for name, count in counter.most_common(limit)]


def extract_task_terms(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z_][A-Za-z0-9_./-]{1,}", text.lower())
    terms: list[str] = []
    seen: set[str] = set()
    for word in words:
        if word in TASK_STOPWORDS or len(word) < 3:
            continue
        if word not in seen:
            terms.append(word)
            seen.add(word)
    return terms[:8]


def candidate_reasons(path: str, task_terms: list[str]) -> tuple[int, list[str]]:
    lowered = path.lower()
    score = 0
    reasons: list[str] = []
    penalties: list[str] = []
    for token in ENTRYPOINT_TOKENS:
        if token in lowered:
            score += 2
            reasons.append(f"path contains entry token `{token}`")
    for term in task_terms:
        term_score = 0
        if term in lowered:
            term_score += 4
        elif term.replace("_", "-") in lowered or term.replace("-", "_") in lowered:
            term_score += 3
        if term_score:
            score += term_score
            reasons.append(f"path matches task term `{term}`")
    if lowered.count("/") <= 1:
        score += 1
        reasons.append("near repository root")
    if lowered.startswith(("examples/", "docs/", "tests/")) or lowered == "readme.md":
        score -= 3
        penalties.append("non-code or example path")
    if lowered.startswith(".claude/skills/entry-finder/"):
        score -= 4
        penalties.append("helper implementation path")
    if penalties:
        reasons.extend(penalties)
    return score, reasons


def content_match_weight(path: str) -> int:
    lowered = path.lower()
    suffix = Path(path).suffix.lower()
    if lowered == "readme.md":
        return 0
    if lowered.startswith(("examples/", "docs/")):
        return 0
    if lowered.startswith(("tests/", ".claude/")):
        return 1
    if suffix in {".md", ".json", ".yaml", ".yml", ".toml"}:
        return 1
    return 2


def add_content_hits(cwd: str, task_terms: list[str], scores: dict[str, int], reasons: dict[str, list[str]]) -> None:
    for term in task_terms[:4]:
        for line in run_rg(["-n", "-S", "-m", "2", term], cwd)[:20]:
            path = line.split(":", 1)[0]
            weight = content_match_weight(path)
            if weight <= 0:
                continue
            scores[path] = scores.get(path, 0) + weight
            reasons.setdefault(path, []).append(f"content matches `{term}`")


def build_candidates(cwd: str, task: str, limit: int = 5) -> list[dict[str, Any]]:
    task_terms = extract_task_terms(task)
    files = [path for path in list_repo_files(cwd) if is_text_like(path)]
    scores: dict[str, int] = {}
    reasons: dict[str, list[str]] = {}
    for path in files:
        score, reason_list = candidate_reasons(path, task_terms)
        if score > 0:
            scores[path] = score
            reasons[path] = reason_list
    add_content_hits(cwd, task_terms, scores, reasons)
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit]
    results: list[dict[str, Any]] = []
    for path, score in ranked:
        uniq_reasons = list(dict.fromkeys(reasons.get(path, [])))[:3]
        results.append(
            {
                "path": path,
                "reason": "; ".join(uniq_reasons) or "high heuristic score",
                "signals": uniq_reasons,
                "score": score,
            }
        )
    return results


def entrypoint_candidates(paths: list[str], limit: int = 5) -> list[dict[str, Any]]:
    ranked: list[tuple[int, str, list[str]]] = []
    for path in paths:
        if not is_text_like(path):
            continue
        lowered = path.lower()
        if lowered.startswith(("examples/", "docs/", "tests/", ".claude/")):
            continue
        score = 0
        signals: list[str] = []
        for token in ENTRYPOINT_TOKENS:
            if token in lowered:
                score += 2
                signals.append(f"contains `{token}`")
        if Path(path).name.startswith(("main", "app", "index")):
            score += 2
            signals.append("entry-style basename")
        if score:
            ranked.append((score, path, signals[:3]))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    results = [
        {"path": path, "reason": "; ".join(signals[:3]), "signals": signals[:3], "score": score}
        for score, path, signals in ranked[:limit]
    ]
    if results:
        return results

    fallback_paths = []
    for path in sorted(paths):
        lowered = path.lower()
        if not is_text_like(path):
            continue
        if lowered.startswith(("examples/", "docs/", "tests/", ".claude/")):
            continue
        suffix = Path(path).suffix.lower()
        if suffix in {".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".rb", ".php", ".cs"}:
            fallback_paths.append(path)
        if len(fallback_paths) >= limit:
            break
    return [
        {
            "path": path,
            "reason": "fallback candidate from top-level code inventory",
            "signals": ["fallback candidate"],
            "score": 1,
        }
        for path in fallback_paths
    ]


def classify_symbol_lines(lines: list[str], symbol: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    escaped = re.escape(symbol)
    patterns = [re.compile(pattern.pattern.format(symbol=escaped)) for pattern in DEF_PATTERNS]
    defs: list[dict[str, Any]] = []
    refs: list[dict[str, Any]] = []
    for line in lines:
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        path, line_no, snippet = parts
        item = {"path": path, "line": int(line_no), "snippet": snippet.strip()}
        if any(pattern.search(snippet) for pattern in patterns):
            defs.append(item)
        else:
            refs.append(item)
    return defs[:5], refs[:5]
