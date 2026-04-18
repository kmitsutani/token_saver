# Subagent Economy

- Use a subagent only if it is likely to improve task-model fit, reduce total tokens, reduce latency via parallel work, or keep noisy research out of the main context.
- Give each subagent a narrow deliverable with an explicit output format.
- Require subagents to return a compact handoff: outcome, evidence, next step.
- Do not ask multiple subagents to inspect the same area unless cross-checking is necessary.
- Prefer one subagent that produces a scoped search plan over a large parent-context investigation.
- Before spawning, decide what work remains on the main path so the parent does not idle and re-read context.
