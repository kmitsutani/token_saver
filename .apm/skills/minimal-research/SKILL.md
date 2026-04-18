---
name: minimal-research
description: Produces the smallest viable investigation plan for a task. Use when the next step would otherwise involve broad repository scans, repeated file reads, or open-ended research.
---
Plan the smallest possible investigation that can unlock the task.

When the task is about understanding the current repository, prefer a local Python helper before broad scans:
- `python3 .claude/skills/entry-finder/scripts/repo_map.py --json`
- `python3 .claude/skills/entry-finder/scripts/context_pack.py --task "<task>" --json`
- `python3 .claude/skills/entry-finder/scripts/symbol_skim.py --symbol "<symbol>" --json`

Output sections:
## Hypothesis
## Minimal checks
## Stop condition

Rules:
- Cap the total answer at 10 lines.
- Suggest no more than 3 checks.
- Prefer targeted paths, symbols, or commands over recursive scans.
- For repository entry discovery, start from compressed Python output and then read at most 3 files.
- State what evidence would be sufficient to stop exploring.
- If existing context is already enough, say so and recommend acting immediately.
