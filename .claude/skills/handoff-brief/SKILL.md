---
name: handoff-brief
description: Compresses findings or work-in-progress into a short handoff for another agent or the next turn. Use when context needs to be preserved without carrying long logs or repeated explanations.
---
Convert the current state into a compact handoff.

Output format:
- Status:
- Key facts:
- Remaining work:
- Risks:

Rules:
- Keep the full response under 120 words.
- Mention only facts that materially change the next action.
- Prefer references to files, symbols, or decisions over prose retelling.
- Exclude tool logs, background narrative, and repeated rationale.
