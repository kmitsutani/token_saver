---
name: compact-task
description: Compresses a broad user request into a minimal execution brief. Use when the task is underspecified, contains extra narrative, or would benefit from a short objective/constraints/success-criteria rewrite before acting.
---
Rewrite the current request into a compact execution brief before doing substantive work.

Output format:
1. Goal
2. Constraints
3. Success criteria
4. First action

Rules:
- Use at most 8 lines total.
- Remove narrative, repetition, and politeness filler.
- Preserve explicit constraints, deadlines, and non-goals.
- If something important is unknown, include at most 2 open questions.
- Do not start implementation in this skill. Produce the brief only.
