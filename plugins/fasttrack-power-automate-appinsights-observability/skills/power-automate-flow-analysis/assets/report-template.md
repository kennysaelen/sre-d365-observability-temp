# Power Automate flow analysis

## Scope

| Field | Value |
|---|---|
| Source / application / environment ID | |
| Runtime flow ID / escaped latest label | |
| Requested/default UTC window `[start, end)` / observation clock | |
| Contract version / tables / duration units / bucket size | |
| Query validation / errors / truncation / partitions | |

Historical export only: current service state is unverified. Export has a
24-hour delivery SLA and is not lossless.

## Executive finding

State observed outcome pattern, duration pattern, strongest evidence, confidence,
and next check. Do not call a within-window pattern a proven regression.

## Telemetry coverage and population

| Category | Rows | First/last event | Missing IDs | Conflicts / invalid duration | Sampling / export caveat |
|---|---:|---|---:|---|---|

## Historical telemetry statistics and trend

Report every outcome bucket, observed identifiable runs, duration sample count,
median/p95/cumulative duration, and Failed / (Succeeded + Failed).

| UTC bucket bounds | Runs | Outcomes | Eligible durations | Median ms | p95 ms |
|---|---:|---|---:|---:|---:|

## Telemetry action and trigger patterns

These are observed instances in the window, not complete per-run cohorts.

| Name / type | Kind | Instances | Failed | Skipped | Other | Eligible samples | Median / p95 ms | Sanitized codes |
|---|---|---:|---:|---:|---:|---:|---|---|

## Representative exported executions

| Source / observation clock UTC | Selection reason | Exact RunId | UTC start | Outcome | Duration ms | Handoff window |
|---|---|---|---|---|---|---|
| Telemetry | Latest exported success | | | | | |
| Telemetry | Latest exported failure | | | | | |
| Telemetry | Slowest eligible exported run | | | | | |

Use "no observed candidate" for missing classes. Attach source, environment,
FlowId, observation clock, and coverage limitations to each handoff.
These are latest observed candidates, not latest-service/current-state claims.

## Findings, limitations, and next checks

| Finding | Evidence level | Confidence | Source / snapshot / supporting observation | Next read-only check |
|---|---|---|---|---|

Include recent-tail uncertainty, unavailable categories, cohort boundaries,
and any unresolved correlation or query limitations.
