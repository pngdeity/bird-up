# ADR-005: Schema Calibration Strategy

- **Date:** 2026-05-19
- **Status:** Accepted

## Context and Problem Statement

The column positions in the sample PDF (`data/1000-page-each.pdf`)
may differ from the real 300GB PDF. The sample-derived snippet had a
+2.6pt uniform offset from the actual content stream positions. The
real PDF could have different margins, a different print driver
version, or additional columns. The pre-flight phase must detect
these differences. The question is whether to auto-apply corrections
or report them for manual review.

## Decision Drivers

- Schema correctness is the foundation — an automated error cascades to 1.7B rows
- Offset types vary in risk: uniform offset is safe, non-uniform is suspicious
- Human-in-the-loop for high-risk changes preserves accountability
- Audit trail: the original sample-derived schema must be preserved

## Architecture Decision

**Pre-flight reports discrepancies. Never auto-updates the schema.**

The pre-flight samples pages logarithmically from the real PDF,
extracts actual x-positions, computes per-column deltas against the
config schema, and writes a proposed corrected schema to
`schema_proposed.json`. The human reviews `diff schema.json
schema_proposed.json` and promotes with `cp`. Three-tier severity
classification:

| Scenario | Pre-flight Action | Human Action |
|----------|------------------|--------------|
| Uniform offset (all columns ±Δ) | Report: "Uniform +2.6pt offset detected. Accept?" | `cp schema_proposed.json schema.json` |
| Non-uniform drift (some columns moved) | Report: "Manual review required." Write `schema_proposed.json`. | Review diff manually. Promote if correct. |
| Structural mismatch (new or missing columns) | Report: "Full resurvey required." Block extraction. | Investigate real PDF. May need new sample export or discovery. |

## Alternatives Considered

| Alternative | Assessment |
|-------------|------------|
| **Auto-apply any offset** | Uniform offset is safe, but non-uniform offset indicates a different print layout. Auto-applying a non-uniform offset would silently produce misaligned columns. Risk of silent data corruption is too high. |
| **No pre-flight; validate at extraction time** | Errors detected mid-extraction after significant compute investment. Cheaper to detect before extraction begins. |
| **Discover schema from real PDF at extraction time** | Requires per-page x-position analysis on 1.7B pages. Computationally expensive. Also risks non-deterministic behavior if the real PDF has layout inconsistencies. Pre-computed schema is fast and stable. |

## Consequences

**Positive:**
- Human gates the most dangerous change (structural mismatch)
- Audit trail preserved — original schema never overwritten automatically
- Pre-flight is cheap (~30 minutes sampling 20 pages from a 300GB file)

**Negative:**
- Requires human availability to review and promote schema changes
- Uniform offset (low risk) also requires human approval — could be automated if risk tolerance changes
