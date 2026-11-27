"""Opt-in execution of real KQL against synthetic inline tables, never production fixtures."""

import json
import os
import re
import shutil
import subprocess
import unittest
import urllib.error
import urllib.request
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BLOCKS = dict(re.findall(
    r"<!-- kql:([\w-]+) -->\s*```kusto\n(.*?)\n```",
    (ROOT / "shared" / "telemetry-queries.md").read_text(encoding="utf-8"),
    re.DOTALL,
))
ENVIRONMENT = "11111111-1111-1111-1111-111111111111"
FLOW = "22222222-2222-2222-2222-222222222222"
APPLICATION = (
    "/subscriptions/00000000-0000-0000-0000-000000000000"
    "/resourceGroups/sample/providers/microsoft.insights/components/sample"
)
DEFAULTS = {
    "StartTimeUtc": "2026-01-01T00:00:00Z",
    "EndTimeUtc": "2026-01-02T00:00:00Z",
    "ObservedAtUtc": "2026-01-03T00:00:00Z",
    "EnvironmentId": ENVIRONMENT,
    "FlowId": "",
    "RunId": "",
    "ApplicationResourceId": APPLICATION,
    "BucketSize": "1h",
    "AllowParentRunId": "false",
    "AllowRunOperationId": "false",
}


def assemble(result, adapter="app-adapter", overrides=None):
    parameters = dict(DEFAULTS, **(overrides or {}))
    query = "\n".join(BLOCKS[key] for key in ("parameters", adapter, "normalize", result))
    for key, value in parameters.items():
        query = query.replace("{{" + key + "}}", value)
    if "{{" in query or "}}" in query:
        raise ValueError("Unresolved query template")
    return query


class QueryClient:
    def __init__(self, app_id):
        self.app_id = str(uuid.UUID(app_id))
        executable = shutil.which("az")
        if executable is None:
            raise RuntimeError("Azure CLI is required for opt-in query tests")
        self.token = subprocess.run(
            [executable, "account", "get-access-token", "--resource",
             "https://api.applicationinsights.io", "--query", "accessToken", "-o", "tsv"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def execute(self, query):
        request = urllib.request.Request(
            f"https://api.applicationinsights.io/v1/apps/{self.app_id}/query",
            data=json.dumps({"query": query}).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"KQL service returned {error.code}: {error.read().decode()}") from error
        if "error" in result:
            raise RuntimeError(f"KQL query failed or returned partial data: {result['error']}")
        table = result["tables"][0]
        columns = [column["name"] for column in table["columns"]]
        return [dict(zip(columns, row)) for row in table["rows"]]


def event(span, *, kind="Run", run="RUN-A", status="", success=True, duration=100,
          time="2026-01-01T12:00:00Z", flow=FLOW, environment=ENVIRONMENT, name="item"):
    data = {"FlowDisplayName": "Synthetic flow", "RunId": run}
    if status:
        data["status"] = status
    if kind == "Action":
        data.update(actionName=name, actionType="Compose")
    return {
        "kind": kind, "time": time, "span": span, "parent": run,
        "operation": run if kind == "Run" else f"operation-{span}",
        "name": flow if kind == "Run" else name, "success": success,
        "duration": duration,
        "dimensions": {
            "resourceProvider": "Cloud Flow", "environmentId": environment,
            "resourceId": flow,
            "signalCategory": {
                "Run": "Cloud flow runs", "Action": "Cloud flow actions",
                "Trigger": "Cloud flow triggers",
            }[kind],
            "Data": json.dumps(data),
        },
    }


def inline_tables(events, adapter):
    app = adapter == "app-adapter"
    names = ("requests", "dependencies") if app else ("AppRequests", "AppDependencies")
    schema = (
        "timestamp:datetime,customDimensions:dynamic,id:string,operation_Id:string,"
        "operation_ParentId:string,name:string,success:string,duration:real,"
        "resultCode:string,itemCount:long,_ResourceId:string"
        if app else
        "TimeGenerated:datetime,Properties:dynamic,Id:string,OperationId:string,"
        "ParentId:string,Name:string,Success:bool,DurationMs:real,"
        "ResultCode:string,ItemCount:long,_ResourceId:string"
    )
    tables = []
    for index, name in enumerate(names):
        rows = []
        for item in events:
            if (item["kind"] == "Run") != (index == 0):
                continue
            success = item["success"]
            values = [
                f"datetime({item['time']})",
                f"dynamic({json.dumps(item['dimensions'])})",
                json.dumps(item["span"]), json.dumps(item["operation"]),
                json.dumps(item["parent"]), json.dumps(item["name"]),
                json.dumps(str(success)) if app else str(success).lower(),
                "real(null)" if item["duration"] is None else str(item["duration"]),
                '"Ok"', "1", json.dumps(APPLICATION),
            ]
            rows.append(", ".join(values))
        tables.append(f"let {name} = datatable({schema})[\n" + ",\n".join(rows) + "\n];")
    return "\n".join(tables)


class QueryAssemblyTests(unittest.TestCase):
    def test_all_blocks_assemble_without_templates(self):
        for adapter in ("app-adapter", "workspace-adapter"):
            query = assemble("flow-metrics", adapter)
            self.assertNotIn("{{", query)
            self.assertIn('let _allowParentRunId = false;', query)


@unittest.skipUnless(os.environ.get("PA_TEST_APP_ID"), "Set PA_TEST_APP_ID for live KQL tests")
class KqlBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = QueryClient(os.environ["PA_TEST_APP_ID"])

    def execute(self, events, result, adapter, overrides=None):
        return self.client.execute(
            inline_tables(events, adapter) + "\n" + assemble(result, adapter, overrides)
        )

    def test_every_result_executes_for_both_adapters(self):
        excluded = {"parameters", "app-adapter", "workspace-adapter", "normalize"}
        rows = [event("r"), event("a", kind="Action", status="Succeeded")]
        for adapter in ("app-adapter", "workspace-adapter"):
            for result in BLOCKS.keys() - excluded:
                with self.subTest(adapter=adapter, result=result):
                    self.execute(rows, result, adapter, {"FlowId": FLOW, "RunId": "RUN-A"})

    def test_skipped_true_duplicates_and_loop_instances(self):
        rows = [
            event("r"), event("a1", kind="Action", status="Succeeded"),
            event("a1", kind="Action", status="Succeeded"),
            event("a2", kind="Action", status="Succeeded"),
            event("a3", kind="Action", status="Skipped"),
        ]
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                result = self.execute(rows, "action-metrics", adapter)[0]
                self.assertEqual((result["Instances"], result["Succeeded"], result["Skipped"]), (3, 2, 1))
                self.assertEqual(result["DurationSamples"], 2)

    def test_conflicting_runs_are_ambiguous_and_durationless(self):
        rows = [event("r1"), event("r2", success=False)]
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                result = self.execute(rows, "flow-metrics", adapter)[0]
                self.assertEqual((result["ObservedRuns"], result["Ambiguous"]), (1, 1))
                self.assertEqual(result["DurationSamples"], 0)
                self.assertIsNone(result["TotalMs"])
                self.assertIsNone(result["FailureRatePct"])

    def test_zero_and_invalid_durations_and_unknown_status(self):
        rows = [
            event("r0", run="ZERO", duration=0),
            event("r1", run="NEGATIVE", duration=-1),
            event("r2", run="MISSING", duration=None),
            event("r3", run="UNKNOWN", status="NewStatus", duration=50),
        ]
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                result = self.execute(rows, "flow-metrics", adapter)[0]
                self.assertEqual((result["ObservedRuns"], result["Unknown"]), (4, 1))
                self.assertEqual((result["DurationSamples"], result["TotalMs"]), (1, 0))

    def test_scope_and_half_open_custom_window(self):
        rows = [
            event("start", time="2026-01-01T12:00:00Z"),
            event("end", run="END", time="2026-01-01T13:00:00Z"),
            event("other-flow", flow="33333333-3333-3333-3333-333333333333"),
            event("other-env", environment="44444444-4444-4444-4444-444444444444"),
        ]
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                result = self.execute(rows, "flow-metrics", adapter, {
                    "FlowId": FLOW, "StartTimeUtc": "2026-01-01T12:00:00Z",
                    "EndTimeUtc": "2026-01-01T13:00:00Z",
                })
                self.assertEqual(len(result), 1)
                self.assertEqual(result[0]["ObservedRuns"], 1)

    def test_parent_fallback_is_opt_in_and_never_uses_dependency_operation(self):
        trigger = event("trigger", kind="Trigger")
        trigger["dimensions"]["Data"] = "{}"
        rows = [event("r"), trigger]
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                uncorrelated = self.execute(rows, "timeline", adapter, {"FlowId": FLOW, "RunId": "RUN-A"})
                correlated = self.execute(rows, "timeline", adapter, {
                    "FlowId": FLOW, "RunId": "RUN-A", "AllowParentRunId": "true",
                })
                self.assertEqual(len(uncorrelated), 1)
                self.assertEqual(len(correlated), 2)
                self.assertEqual({row["RunId"] for row in correlated}, {"RUN-A"})

    def test_missing_categories_and_empty_drilldown_ids(self):
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                coverage = self.execute([event("r")], "coverage", adapter)
                self.assertEqual(next(row["Rows"] for row in coverage if row["Kind"] == "Action"), 0)
                self.assertEqual(self.execute([event("r")], "timeline", adapter), [])

    def test_conflicting_span_or_status_is_not_reported_as_success(self):
        rows = [
            event("r"), event("same", kind="Action", status="Succeeded"),
            event("same", kind="Action", status="Failed", success=False),
            event("contradiction", kind="Action", status="Failed", success=True),
        ]
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                result = self.execute(rows, "action-metrics", adapter)[0]
                self.assertEqual(result["Instances"], 2)
                self.assertEqual(result["Succeeded"], 0)
                self.assertEqual(result["DurationSamples"], 0)
                coverage = self.execute(rows, "coverage", adapter)
                action = next(row for row in coverage if row["Kind"] == "Action")
                self.assertEqual(action["ConflictingSpans"], 1)
                self.assertEqual(action["StatusConflicts"], 1)

    def test_missing_identifiers_and_malformed_metadata_stay_coverage_gaps(self):
        missing_run = event("no-run", run="")
        missing_flow = event("no-flow", flow="")
        malformed = event("bad-data")
        malformed["dimensions"]["Data"] = "not-json"
        for adapter in ("app-adapter", "workspace-adapter"):
            with self.subTest(adapter=adapter):
                rows = [event("r"), missing_run, missing_flow, malformed]
                result = self.execute(rows, "flow-metrics", adapter)
                self.assertEqual(len(result), 1)
                self.assertEqual(result[0]["ObservedRuns"], 1)
                coverage = self.execute(rows, "coverage", adapter)
                run = next(row for row in coverage if row["Kind"] == "Run")
                self.assertEqual((run["MissingRun"], run["MissingFlow"], run["BadData"]), (2, 1, 1))

    def test_workspace_requires_application_scope(self):
        result = self.execute(
            [event("r")], "flow-metrics", "workspace-adapter",
            {"ApplicationResourceId": ""},
        )
        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
