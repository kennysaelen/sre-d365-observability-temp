# Power Automate flow analysis

Analyzes one exact runtime flow ID in one environment using historical telemetry
only. Uses seven days only when no window is supplied; exact time overrides are
honored. Workspace queries also require the target Application Insights resource
ID. Delayed, non-lossless export cannot verify current service state.

Example: "Analyze this flow over the past three days and identify a successful,
failed, and slow execution worth investigating."

See [SKILL.md](SKILL.md). All references needed at runtime are local. Edit
generated telemetry references in the plugin's canonical `shared/`
sources, then synchronize them. No Power Automate MCP connector is required.
