---
name: entry-finder
description: Finds the best starting files for a repository task. Use when the user asks where a flow starts, where logic lives, or which files to read first.
---
For repository investigation, begin with local Python helpers instead of broad scans.

Preferred sequence:
1. Run `python3 .claude/skills/entry-finder/scripts/context_pack.py --task "<task>" --json`.
2. If the task is still broad, run `python3 .claude/skills/entry-finder/scripts/repo_map.py --json`.
3. If a concrete symbol appears, run `python3 .claude/skills/entry-finder/scripts/symbol_skim.py --symbol "<symbol>" --json`.

Output format:
- Best starting files
- Why these files
- Next reads

Rules:
- Read at most 3 files before reassessing.
- Prefer compressed JSON output from the helper scripts over raw recursive search results.
- If helper output is low confidence, say so and narrow the query instead of scanning the whole repo.
- Use `examples/sample-output.md` as the expected shape reference.
