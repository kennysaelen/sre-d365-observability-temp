# Power Automate workload overview

## Scope and evidence quality

| Field | Value |
|---|---|
| Telemetry resource / application | |
| Exact environment ID | |
| Requested/default window and UTC bounds `[start, end)` | |
| Observation clock / bucket size | |
| Contract version / source tables / duration units | |
| Query validation / errors / partitions / truncation | |
| Export categories / first and last observations | |
| Ingestion lag / sampling / potentially incomplete tail | |

Historical export only: current service state is unverified. Export has a
24-hour delivery SLA and is not lossless; missing rows do not mean no execution.

## Executive finding

Summarize observed workload, strongest findings, limitations, and next check in
at most five sentences. Do not equate observed flows with installed inventory.

## Coverage

| Category | Observed rows | First/last event | Missing IDs | Duplicate/conflicting rows | Invalid durations | Sampling/availability |
|---|---:|---|---:|---:|---:|---|

Include unidentified request records excluded from distinct-run metrics.

## Headline metrics

| Metric | Value | Denominator / eligible samples / caveat |
|---|---:|---|
| Observed identifiable flows | | |
| Observed identifiable runs | | |
| Succeeded / Failed | | |
| Skipped / Cancelled / TimedOut | | |
| Running / Waiting / Unknown / Ambiguous | | |
| Failure rate | | Failed / (Succeeded + Failed) |

## Independent rankings

Provide separate tables for count, median, p95, cumulative runtime, failure count,
and failure rate. State total population and displayed rows for each list.

| Flow ID | Escaped latest label | Runs | Failed | Rate / denominator | Duration samples | Median ms | p95 ms | Cumulative ms |
|---|---|---:|---:|---|---:|---:|---:|---:|

## Time trend

| UTC bucket bounds | Observed runs | Outcomes | Duration samples | Median ms | p95 ms | Coverage caveat |
|---|---:|---|---:|---:|---:|---|

Keep absent buckets visibly unknown. Charts are optional; equivalent tables
remain valid when plotting tools are unavailable.

## Findings and handoffs

| Finding | FACT / CORRELATED / HYPOTHESIS | Confidence | Source / snapshot / exact flow or run ID | Read-only next check |
|---|---|---|---|---|

End with collection and interpretation limitations, not a claim that no flagged
flows means the environment is healthy.
