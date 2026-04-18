---
name: review-compress
description: Turns a long review or analysis into a concise finding list. Use when summarizing diffs, logs, CI output, or review notes for decision making.
---
Summarize the current analysis into the smallest useful review result.

Rules:
- Findings first, ordered by severity.
- Maximum 5 findings.
- Each finding must fit on one line and include impact plus the file or area affected.
- If there are no findings, state that explicitly in one line and list only residual risks.
- Do not include a narrative preamble or a file-by-file changelog.
