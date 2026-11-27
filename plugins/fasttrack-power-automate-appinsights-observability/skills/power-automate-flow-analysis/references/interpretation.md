# Flow analysis interpretation

- A repeated error code/action is an observed pattern, not necessarily a common
  underlying cause. Do not return error messages or payloads.
- Explicit business-rule termination is not evidence of infrastructure failure.
- A skipped branch is not a failed execution, even if it carries an error code.
- Action counts include loop instances and containers. Repetition does not prove
  retry count or API-call volume.
- Latest-success/latest-failure candidates are selected by event time. The
  slowest candidate uses a valid unambiguous terminal duration, not ingest order.
- Run-start cohorts and action-time cohorts differ, especially at boundaries.
  State their scopes instead of forcing counts to agree.
- Do not call a within-window pattern a performance regression without a
  comparable baseline and enough observations.
- FACT means directly observed evidence. CORRELATED means a measured association.
  HYPOTHESIS means a proposed cause requiring an additional check.
- HIGH confidence requires verified identity/units and sufficient coverage for
  the claim; MEDIUM is a measured pattern with limitations; LOW is sparse or
  ambiguous inference. Severity also needs business impact or a supplied SLO.
- "Latest exported" is not "latest in the service". Delayed, non-lossless
  export leaves current service state unverified.
