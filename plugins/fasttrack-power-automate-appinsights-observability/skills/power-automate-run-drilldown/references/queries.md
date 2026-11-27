# Run drilldown query procedure

Use authorized telemetry with
[the query library](telemetry-queries.md) and
[contract](telemetry-contract.md), not sibling skill files.

1. Bind source, exact environment, and nonempty runtime FlowId. Initially leave
   RunId empty solely for bounded identity discovery. Disable both fallbacks.
2. Probe schema and run `identity-probe` and `correlation-integrity` on that
   flow/window. Verify Data.RunId, ParentId, and the known request keys.
   Dependency OperationId is not a fallback. Enable only demonstrated mappings.
3. Bind the exact RunId for every following result. Reject empty FlowId or
   RunId before submitting run-detail/timeline queries.
4. Run `coverage`, `cardinality`, and `run-detail`. An action-only export match
   permits an incomplete exported timeline, not a fabricated telemetry request
   outcome/duration.
5. Run `timeline` if at most 2,000 rows (or the smaller host limit); otherwise
   partition by disjoint time bounds preserving all equal-time span instances,
   reconcile total rows, and sort the complete result.
6. Run `action-metrics` with the exact RunId if a compact per-action summary is
   useful. Do not discard skipped actions or containers to make counts agree
   with request counts.

The exported timeline is a set of observed intervals, not a control-flow graph.
`IntervalEnd` is only exported start plus verified reported duration.
Boundary clipping or missing categories must remain visible. A new search with
wider bounds is a separate, disclosed query; do not silently change the request.
The exported outcome is an observation, not verified current service state.
