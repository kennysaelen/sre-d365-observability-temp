# Overview query procedure

Use the local [query library](telemetry-queries.md) and
[contract](telemetry-contract.md). Never reach outside this installed skill.

1. Set parameters with the requested interval, or seven days only if omitted.
   Set FlowId/RunId empty. Choose an appropriate BucketSize from the contract.
   Select exactly one probed adapter. Leave fallbacks false initially.
2. Assemble `parameters + adapter + normalize + coverage`, then repeat with
   `identity-probe`, `correlation-integrity`, and `cardinality` result blocks.
   Coverage is scoped to the exact source/application/environment.
3. Enable parent/request-operation fallbacks only when the probe proves them;
   repeat coverage if the mapping changes. Unknown parent-only records remain
   uncorrelated; this does not remove other identifiable runs.
4. Run `flow-metrics` and `trend`. Cardinality must fit 5,000 flow groups;
   otherwise partition by complete FlowId sets and reconcile every partition.
   Do not average partition percentiles. For global rankings merge full
   per-flow metrics; calculate global percentiles from raw run observations.
5. Derive separate top-20 lists by ObservedRuns, MedianMs, P95Ms, TotalMs,
   Failed, and FailureRatePct, ordering ties by FlowId. Exclude null duration
   metrics only from the corresponding duration ranking, not overall counts.
6. `action-metrics` is optional and should use exact candidate FlowId filters
   to avoid unnecessary environment-wide detail. Check its group count first.

All run metrics describe identifiable request executions whose exported start
falls in `[start, end)`. They are not inventory counts or active concurrency.
Do not run `timeline` for every flow as part of this overview.

If telemetry is unavailable, mark environment-wide rankings unavailable.
Latest exported evidence does not establish the latest service execution.
