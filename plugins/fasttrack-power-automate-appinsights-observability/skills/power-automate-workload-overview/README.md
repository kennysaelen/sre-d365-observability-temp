# Power Automate workload overview

Analyzes observed flows in one environment. Defaults to seven days only when no
window is supplied; accepts a
relative interval or exact UTC bounds. Requires an authorized telemetry source,
environment GUID, and the application resource ID for workspace queries.
Uses historical export only; reports explicitly leave current state unverified.

Example: "Show my top Power Automate flows by usage, p95 duration, and failures
over the last 24 hours in this environment."

Start with [SKILL.md](SKILL.md). The local reference files and report template
are included for standalone installation. Generated telemetry
references must be updated through the plugin's `shared/` sources
and synchronization script. No Power Automate MCP connector is required.
