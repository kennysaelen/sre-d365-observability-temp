# Run drilldown interpretation

- FACT: a source-labelled recorded run outcome, failed parse, skipped branch,
  Wait interval, or independently identified repeated action instance.
- Successful Terminate action plus failed request is consistent with deliberate
  run failure, not contradictory evidence. It does not by itself prove intent:
  use approved scenario context or confirmed run-history evidence.
- The export can record skipped actions as success=True. Use explicit status.
- CORRELATED: a slow action interval overlapping most of a long run. Without a
  control-flow graph, do not claim a critical path or precise duration attribution.
- HYPOTHESIS: a connector outage, SQL blocking, retry storm, or unobserved child
  execution inferred solely from names, overlap, gaps, or missing rows.
- Exported run duration and transactional run-history duration can differ.
  Report both when known without claiming they are identical clocks.
- Reconstruct only intervals actually present. A container encloses work;
  adding its duration to child durations double counts elapsed time.
- HIGH confidence applies to verified exact-ID observations. MEDIUM applies to
  associations with caveats; LOW applies to sparse/ambiguous causal hypotheses.
  An incomplete timeline can still support a high-confidence narrow fact, not
  a complete end-to-end conclusion.
- No exported request means the run outcome is unavailable, not derivable
  from the action outcomes. Historical observations do not verify current state.
- `runAfter` edges, branch conditions, and error handlers are not supplied by
  these queries. "Not Succeeded" is not a sufficient root-failure test.
- Distinct spans preserve observed loop instances; missing export and truncated
  detail cannot establish total attempts. Never infer a definition graph.
