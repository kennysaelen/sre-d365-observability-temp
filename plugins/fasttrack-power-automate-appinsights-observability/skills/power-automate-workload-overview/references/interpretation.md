# Overview interpretation

- FACT: retained identifiable requests and their exported outcomes/durations.
  This is observed workload, not installed-flow inventory or guaranteed totals.
- Failure denominator is Succeeded + Failed. Include excluded-outcome counts.
  A high failure count and high failure rate answer different questions.
- Compare volume, typical duration, tail duration, and cumulative runtime
  independently. None alone establishes business criticality.
- Duration rankings require eligible sample counts; low samples limit tail
  interpretation. Cumulative runtime is not cost or active concurrency.
- No rows may mean no activity, delayed export, disabled categories, filtering,
  retention, or collection loss. Do not call it healthy or inactive.
- CORRELATED: coincident changes across flows. Shared timing is not shared cause.
- HYPOTHESIS: an outage, changed connector, or resource contention without
  corroboration. Do not promote it to FACT from counts alone.
- HIGH confidence requires unambiguous identity, valid units/outcomes, and
  adequate coverage for the specific claim. MEDIUM allows a measured pattern
  with disclosed coverage limits. LOW applies to sparse or ambiguous inference.
- Severity requires impact context or an explicit SLO; absolute counts alone
  do not establish a critical incident.
- Latest exported evidence is not proof of the latest execution or current
  health. Delayed, non-lossless export cannot verify current service state.
