# Flow analysis query procedure

Read [the local query library](telemetry-queries.md)
and [contract](telemetry-contract.md), then follow the KQL procedure below.

1. If given only a name, use bounded overview `flow-metrics` discovery to list
   exact candidate IDs. If bounded telemetry discovery cannot
   resolve it, request an exact runtime FlowId; never scan other
   environments or substitute a workflow ID. Resolve ambiguity before analysis.
2. Bind one nonempty FlowId and exact environment. RunId stays empty. Honor the
   user window, defaulting to seven days only when omitted.
3. Run `coverage`, `identity-probe`, `correlation-integrity`, and `cardinality`
   with fallbacks initially off. Enable only proved relationships; repeat
   coverage after any mapping change.
4. Run `flow-metrics` and `trend` for the full run population.
5. Run `run-candidates` only after budgeting the identifiable-run count.
   Choose latest exported Succeeded, latest exported Failed, and largest valid duration, each
   with a stable RunId tie-breaker. Disclose absent candidate classes.
6. Run `action-metrics` after checking DependencyGroups. It aggregates each
   observed action/trigger instance in the window, including all retained loop
   iterations and skips. Do not interpret group instances as unique runs.
7. For a selected run, hand off exact source/environment/flow/run and bounds to
   run drilldown. Do not silently turn this skill into a full timeline scan.

The run population uses request start time; action metrics use action event
time. State that difference. To compare actions specifically for the selected
run cohort, join to the unique Runs keys and disclose actions outside the fetch
window as unavailable. Never join raw requests to raw dependencies.
Latest exported candidates describe this window's observations, not the latest
service state.
