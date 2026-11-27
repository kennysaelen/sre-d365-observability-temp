# Power Automate run drilldown

Investigates one exact environment/flow/run tuple using historical export only.
Requires authorized telemetry and uses a disclosed last-seven-days search only
if no window/hint is supplied. Exact bounds override that default. Workspace
queries also require the app resource ID. No execution graph or current state
can be inferred from these observed intervals.

Example: "Investigate this flow execution. Explain its failed and skipped
actions, timing, repeated instances, and export coverage gaps."

See [SKILL.md](SKILL.md). No Power Automate MCP connector, Agent Knowledge upload,
or sibling skill is required. Current service state remains unverified.
Synchronize shared telemetry references from the
plugin's `shared/` directory rather than editing local copies.
