# Sample Output

```json
{
  "summary": "Ranked candidate files for task `find auth entry point` using path and content heuristics.",
  "top_candidates": [
    {
      "path": "src/auth/router.py",
      "reason": "path contains entry token `router`; path matches task term `auth`",
      "signals": [
        "path contains entry token `router`",
        "path matches task term `auth`"
      ],
      "score": 9
    }
  ],
  "next_reads": [
    "src/auth/router.py",
    "src/auth/service.py"
  ],
  "confidence": "high"
}
```
