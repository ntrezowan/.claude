---
name: troubleshoot
description: diagnose faults, incidents, degraded services, unexpected behavior, failed deployments, runtime errors, performance problems, or infrastructure issues using an evidence-driven live-system handoff loop. use for any technology when the user reports a symptom or asks why something is broken.
---

# Troubleshoot

1. Discover context and read relevant local hard rules/known issues if available.
2. State the symptom and 2–4 ranked hypotheses. Start at the lowest shared layer when multiple systems fail together.
3. Give one batch of 5–15 read-only diagnostic commands for the owner to run. State target/context first and what evidence would distinguish the hypotheses.
4. Never ask for secret output. Mark a command `🛑 prints secret` if unavoidable and ask for a safe derivative such as key names, lengths, counts, or MATCH/DIFFERENT.
5. Use returned evidence to prune hypotheses. Readiness/heartbeat is not proof of the failing dependency; test the actual failure path.
6. Before a consequential fix: root cause + evidence, blast radius, rollback, then wait for explicit approval.
7. Finish with verification that proves recovery. Offer to record a durable incident/known issue only when useful; documentation follows the `document` model.

## Subagent routing
<!-- cc-2026-12-01 -->
- Symptom that may have happened before, or a recurring problem: `incident-historian` before ranking hypotheses.
- Cross-repo wiring question: `repo-scout`.
