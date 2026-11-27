# FastTrack Power Automate App Insights Observability

A read-only, instruction-based Azure SRE Agent plugin for historical Power
Automate Application Insights and Log Analytics telemetry only.
It is separate from the Dynamics 365 Finance and Operations
plugin and does not change its recipe or coordinator.

## Included skills

| Skill | Purpose |
|---|---|
| [power-automate-workload-overview](skills/power-automate-workload-overview/SKILL.md) | Environment-wide observed workload, outcomes, top flows, duration rankings, and trends. |
| [power-automate-flow-analysis](skills/power-automate-flow-analysis/SKILL.md) | One flow's historical patterns and exported successful, failed, and slow-run candidates. |
| [power-automate-run-drilldown](skills/power-automate-run-drilldown/SKILL.md) | One exact execution's observed outcome and trigger/action intervals, preserving skips and loop instances. |

All three skills default to seven days only when the user does not supply a
relative interval, explicit UTC bounds, or a run time hint. Explicit windows are
honored exactly, without rounding or removing the recent tail. Run drilldown
requires an exact environment/flow/run tuple and discloses all searched bounds.

## Historical-only scope

Counts, rates, rankings, and percentiles describe retained exported observations.
Microsoft documents a 24-hour delivery SLA and non-lossless export. Missing
export is never proof of no execution, inactivity, or current health. "Latest
exported" is not "latest in the service"; reported Running/Waiting outcomes are
historical observations, not current status.

The plugin does not retrieve transactional run history or flow definitions,
infer execution graphs, establish retry counts from repeated names, or prove
root causes from timing alone. Cross-flow cause clustering and cross-period
regression analysis are outside this initial release.

## Prerequisites

- An Azure SRE Agent with permission to install plugins.
- Authorized Application Insights or Log Analytics
  query access, and cloud flow export enabled for the desired run, trigger, and
  action categories. These categories can be configured independently.
- An exact environment ID; workspace queries also need
  the target Application Insights resource ID to prevent cross-application data.
- At least one compatible read-only query tool listed in each skill, bound to
  the authorized source. Query validation and charting are used when available;
  tables remain a fallback for optional charts.

The plugin does not deploy resources, grant access, configure export, upload
Agent Knowledge, or configure connectors. There is no Power Automate MCP or
FlowAgent dependency and no Power Platform credential requirement. Telemetry
query access still requires the host's authorized Azure connection.

## Install

Commit and push the plugin to a repository accessible to Azure SRE Agent first.
In **Builder > Plugins**, choose **Install from URL** using this repository's
canonical host and the plugin path:

```text
Repository: https://microsoft.ghe.com/kenny-saelen/sre-d365-appinsights-observability-agent
Path: plugins/fasttrack-power-automate-appinsights-observability
```

Verify that three skills were imported, including each skill's `references/`
and `assets/` files. The root marketplace also advertises this plugin; the
existing Dynamics 365 recipe does not install it automatically.
Repository-host support, import, and end-to-end invocation must be verified in
the target Azure SRE Agent; they have not been validated by this release.

If invoking through a custom agent with an explicit skill allow-list, add the
three names to that agent and ensure its routing covers Power Automate. An
existing Dynamics 365-only coordinator does not gain access merely because a
second plugin is installed. No coordinator configuration is changed here.

## Usage

Supply source and environment along with the question:

- "Overview my Power Automate flows over the last seven days."
- "Show the most-used and slowest flows between these UTC timestamps."
- "Analyze this exact flow over the last 24 hours and suggest a run to inspect."
- "Reconstruct this flow/run execution, including failed and skipped actions."

Names are display labels, not keys. Skills resolve ambiguous names before
analysis and report runtime flow IDs, which may differ from creation IDs.
They use only authorized read evidence and never run, edit, publish, cancel,
or retry flows. Reports explicitly state that current service state is unverified.

## Shared contract and standalone packaging

`shared/telemetry-contract.md` and `shared/telemetry-queries.md` are canonical.
The same files are generated into each skill's `references/` directory so an
independently imported skill does not require sibling-directory access or
Agent Knowledge retrieval. Do not edit packaged copies independently.

The contract separates explicit action status from boolean success, gates
identifier fallbacks behind runtime proof, normalizes both table families,
preserves loop instances, handles conflicting/duplicate observations, and
requires explicit coverage/freshness caveats. Plugin and contract version 1.0.0
define this historical-only initial release.

After editing a shared file, run from the repository root:

```powershell
python .\plugins\fasttrack-power-automate-appinsights-observability\scripts\sync_references.py --write
python .\plugins\fasttrack-power-automate-appinsights-observability\scripts\sync_references.py --check
```

Commit generated copies with the source. When changing the contract, update its
version and the skills' expected version together. Increment plugin version for
published changes. Keep the `## Safety` section identical in all three skills.

## Validation

The tests use only Python's standard library. Run package, link, synchronization,
and query-assembly checks:

```powershell
python -B -m unittest discover -s .\plugins\fasttrack-power-automate-appinsights-observability\tests -v
```

KQL behavior tests are opt-in. Set `PA_TEST_APP_ID` to an authorized Application
Insights App ID and use an Azure CLI profile with query access:

```powershell
$env:AZURE_CONFIG_DIR = '<isolated-profile-directory>'
$env:PA_TEST_APP_ID = '<application-insights-app-id>'
python -B -m unittest discover -s .\plugins\fasttrack-power-automate-appinsights-observability\tests -v
```

These tests submit synthetic inline tables to the Microsoft query endpoint.
They execute the actual KQL, including both source adapters, rather than a
Python approximation. They do not read production telemetry or change resources.
They cover duplicate/conflicting records, skipped-success semantics, loop
instances, unknown outcomes, missing/zero/invalid durations, exact time/scope
filters, identifier fallback, missing metadata/categories, and empty drilldown
IDs. Without `PA_TEST_APP_ID`, remote KQL tests are explicitly skipped.

No Azure SRE Agent portal import or end-to-end agent invocation is performed by
these checks. Synthetic KQL execution validates query behavior, not export
completeness, every customer's schema, or the host's query-tool bindings.

## References

- [Azure SRE Agent skills](https://learn.microsoft.com/en-us/azure/sre-agent/skills)
- [Plugin installation](https://learn.microsoft.com/en-us/azure/sre-agent/install-plugin-from-url)
- [Cloud flow telemetry](https://learn.microsoft.com/en-us/power-platform/admin/app-insights-cloud-flow)
- [Export configuration and delivery SLA](https://learn.microsoft.com/en-us/power-platform/admin/set-up-export-application-insights)
- [FastTrack dashboard](https://github.com/microsoft/Dynamics-365-FastTrack-Implementation-Assets/tree/master/Administration/MonitoringAndTelemetry/Power%20Automate)
