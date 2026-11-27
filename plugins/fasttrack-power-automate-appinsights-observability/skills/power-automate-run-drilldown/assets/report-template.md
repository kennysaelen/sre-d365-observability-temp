# Power Automate execution drilldown

## Scope and correlation

| Field | Value |
|---|---|
| Source / application / environment ID | |
| Exact runtime flow ID / RunId | |
| UTC search bounds `[start, end)` / observation clock | |
| Contract version / tables / units | |
| Data.RunId / parent / operation mapping evidence | |
| Query validation / errors / partitions / row limits | |

Historical export only: current status is unverified. Export has a 24-hour
delivery SLA and is not lossless.

## Executive finding

State the observed run outcome, duration, failed/slow interval, evidence,
confidence, and most important limitation in at most five sentences.

## Run-level result

| Source / observation clock UTC | Start / end UTC | Observed outcome | Duration ms | Sanitized code | Conflicts / freshness limits |
|---|---|---|---|---|---|

If no exported request exists, mark the result unavailable; do not derive a run
outcome from action outcomes. Show conflicts and timestamps; do not silently
overwrite or sum observations.

## Coverage

| Source / category | Observed rows | First/last time | Missing/conflicting identifiers | Retention / export / boundary caveat |
|---|---:|---|---|---|

## Observed interval timeline

| Source / snapshot UTC | Start UTC | End UTC | Kind | Escaped action / type | Outcome | Duration ms | Sanitized code | Source-specific instance ID |
|---|---|---|---|---|---|---:|---|---|

Preserve repeated action instances, containers, and skipped branches. This table
is not a control-flow graph. No flow definition is retrieved. Explain gaps/overlaps without inventing
edges, retry counts, or critical-path attribution. A skipped branch is not
automatically a cascading failure.

## Findings

| Finding | FACT / CORRELATED / HYPOTHESIS | Confidence | Source / snapshot / exact supporting evidence |
|---|---|---|---|

## Limitations and next check

Describe missing categories, query clipping/truncation, unresolved relationships,
ingestion lag, incomplete export, absent structure, and unobserved external systems.
Recommend a specific read-only
confirmation step; do not retry, modify, or resubmit the flow.
