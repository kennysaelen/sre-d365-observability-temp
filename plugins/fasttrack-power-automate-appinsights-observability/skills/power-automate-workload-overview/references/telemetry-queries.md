# Power Automate query library

Version **1.0.0**. Read `telemetry-contract.md` first. Assemble one query as:
**parameters + exactly one adapter + normalize + exactly one result block**.
These are query-local `let` definitions, not persistent functions.
These blocks produce historical telemetry evidence only. Never interpret the
latest exported run as the latest service run or a current-status lookup.

Run schema probes before choosing the adapter. Use `ValidateQuery` when available;
otherwise record that validation was unavailable, and surface execution errors.
Do not substitute raw user text into KQL. Validate GUIDs, serialize UTC dates and
positive timespans, allow only `true`/`false` flags, and KQL-escape quoted values.
All `{{...}}` tokens must be replaced before execution. Empty FlowId and RunId
are allowed only for discovery; drilldown requires both. Workspace queries
require ApplicationResourceId. Application Insights may leave it empty because
the tool is application-scoped. The observation clock must not precede EndTime.

## Parameters

<!-- kql:parameters -->
```kusto
let _start = datetime({{StartTimeUtc}});
let _end = datetime({{EndTimeUtc}});
let _observedAt = datetime({{ObservedAtUtc}});
let _environment = tolower("{{EnvironmentId}}");
let _flow = tolower("{{FlowId}}");
let _run = "{{RunId}}";
let _application = tolower("{{ApplicationResourceId}}");
let _bucket = time({{BucketSize}});
let _allowParentRunId = {{AllowParentRunId}};
let _allowRunOperationId = {{AllowRunOperationId}};
```

## Application Insights adapter

Numeric `duration` is milliseconds. If `getschema` reports `timespan`, use
`todouble(duration / 1ms)` in both branches instead.

<!-- kql:app-adapter -->
```kusto
let Raw = union
    (requests
    | where timestamp >= _start and timestamp < _end
    | project EventTime=timestamp, SourceKind="Request",
        Dimensions=todynamic(customDimensions), SpanId=tostring(id),
        OperationId=tostring(operation_Id), ParentId=tostring(operation_ParentId),
        EventName=tostring(name), Success=tobool(success),
        DurationMs=todouble(duration), ResultCode=tostring(resultCode),
        SamplingWeight=tolong(column_ifexists("itemCount", long(null))),
        ApplicationId=tolower(tostring(column_ifexists("_ResourceId", ""))),
        IngestedAt=ingestion_time()),
    (dependencies
    | where timestamp >= _start and timestamp < _end
    | project EventTime=timestamp, SourceKind="Dependency",
        Dimensions=todynamic(customDimensions), SpanId=tostring(id),
        OperationId=tostring(operation_Id), ParentId=tostring(operation_ParentId),
        EventName=tostring(name), Success=tobool(success),
        DurationMs=todouble(duration), ResultCode=tostring(resultCode),
        SamplingWeight=tolong(column_ifexists("itemCount", long(null))),
        ApplicationId=tolower(tostring(column_ifexists("_ResourceId", ""))),
        IngestedAt=ingestion_time());
```

## Log Analytics adapter

The application filter is mandatory, including on shared workspaces.

<!-- kql:workspace-adapter -->
```kusto
let Raw = union
    (AppRequests
    | where TimeGenerated >= _start and TimeGenerated < _end
    | where isnotempty(_application) and _ResourceId =~ _application
    | project EventTime=TimeGenerated, SourceKind="Request",
        Dimensions=todynamic(Properties), SpanId=tostring(Id),
        OperationId=tostring(OperationId), ParentId=tostring(ParentId),
        EventName=tostring(Name), Success=tobool(Success),
        DurationMs=todouble(DurationMs), ResultCode=tostring(ResultCode),
        SamplingWeight=tolong(column_ifexists("ItemCount", long(null))),
        ApplicationId=tolower(tostring(_ResourceId)), IngestedAt=ingestion_time()),
    (AppDependencies
    | where TimeGenerated >= _start and TimeGenerated < _end
    | where isnotempty(_application) and _ResourceId =~ _application
    | project EventTime=TimeGenerated, SourceKind="Dependency",
        Dimensions=todynamic(Properties), SpanId=tostring(Id),
        OperationId=tostring(OperationId), ParentId=tostring(ParentId),
        EventName=tostring(Name), Success=tobool(Success),
        DurationMs=todouble(DurationMs), ResultCode=tostring(ResultCode),
        SamplingWeight=tolong(column_ifexists("ItemCount", long(null))),
        ApplicationId=tolower(tostring(_ResourceId)), IngestedAt=ingestion_time());
```

## Normalize and deduplicate

The parser drops payloads before any result is returned. `RunId` fallbacks are
gated, not universal assumptions. Detailed action instances retain their span IDs.

<!-- kql:normalize -->
```kusto
let Normalized = Raw
    | where isnotempty(_environment) and _start < _end and _end <= _observedAt
    | where isempty(_application) or ApplicationId == _application
    | where tostring(Dimensions.resourceProvider) =~ "Cloud Flow"
    | extend EnvironmentId=tolower(tostring(Dimensions.environmentId)),
        FlowId=tolower(tostring(Dimensions.resourceId)),
        Category=tostring(Dimensions.signalCategory),
        Data=parse_json(tostring(Dimensions.Data))
    | where EnvironmentId == _environment
    | where isempty(_flow) or FlowId == _flow
    | extend Kind=case(
        Category == "Cloud flow runs" and SourceKind == "Request", "Run",
        Category == "Cloud flow actions" and SourceKind == "Dependency", "Action",
        Category == "Cloud flow triggers" and SourceKind == "Dependency", "Trigger",
        "Other"),
        DataRunId=tostring(Data.RunId), ReportedStatus=tolower(tostring(Data.status)),
        FlowName=tostring(Data.FlowDisplayName), ActionType=tostring(Data.actionType),
        TriggerType=tostring(Data.tags.triggerType),
        MalformedData=gettype(Data) != "dictionary",
        ErrorCandidate=coalesce(
            tostring(parse_json(tostring(Dimensions.error)).code),
            tostring(parse_json(tostring(Data.error)).code), tostring(Data.code))
    | extend RunId=coalesce(DataRunId,
        iff(_allowParentRunId, ParentId, ""),
        iff(Kind == "Run" and _allowRunOperationId, OperationId, "")),
        IdentityConflict=(_allowParentRunId and isnotempty(DataRunId)
            and isnotempty(ParentId) and DataRunId != ParentId)
            or (_allowRunOperationId and Kind == "Run" and isnotempty(DataRunId)
                and isnotempty(OperationId) and DataRunId != OperationId),
        StatusConflict=(ReportedStatus == "succeeded" and Success == false)
            or (ReportedStatus == "failed" and Success == true),
        Name=iff(Kind == "Run", FlowName, coalesce(tostring(Data.actionName), EventName)),
        ErrorCode=case(isempty(ErrorCandidate), "",
            ErrorCandidate matches regex @"^[A-Za-z][A-Za-z0-9_.-]{0,79}$",
            ErrorCandidate, "[redacted]"),
        InvalidDuration=isnull(DurationMs) or not(isfinite(DurationMs)) or DurationMs < 0
    | extend Outcome=case(
        IdentityConflict or StatusConflict, "Ambiguous",
        ReportedStatus == "skipped", "Skipped",
        ReportedStatus in ("cancelled", "canceled"), "Cancelled",
        ReportedStatus == "timedout", "TimedOut",
        ReportedStatus == "running", "Running",
        ReportedStatus == "waiting", "Waiting",
        ReportedStatus == "succeeded", "Succeeded",
        ReportedStatus == "failed", "Failed",
        isnotempty(ReportedStatus), "Unknown",
        Success == true, "Succeeded", Success == false, "Failed", "Unknown"),
        DurationMs=iff(InvalidDuration, real(null), DurationMs)
    | extend IntervalEnd=EventTime + DurationMs * 1ms,
        Fingerprint=tostring(pack_array(EventTime, Category, FlowId, RunId,
            Name, Outcome, DurationMs, ResultCode, ErrorCode, ActionType,
            OperationId, ParentId, SamplingWeight))
    | project EventTime, IngestedAt, SourceKind, EnvironmentId, FlowId, RunId,
        DataRunId, SpanId, OperationId, ParentId, Kind, Name, FlowName, ActionType,
        TriggerType, Outcome, Success, ReportedStatus, ResultCode, ErrorCode,
        DurationMs, IntervalEnd, InvalidDuration, IdentityConflict, StatusConflict,
        MalformedData, SamplingWeight, Fingerprint;
let Keyed = Normalized
    | where isnotempty(SpanId)
    | summarize Copies=count(), Variants=make_set(Fingerprint, 2),
        arg_max(IngestedAt, *) by SourceKind, EnvironmentId, FlowId, SpanId
    | extend DuplicateConflict=array_length(Variants) > 1
    | project-away Variants;
let Events = union
    (Keyed),
    (Normalized | where isempty(SpanId)
        | extend Copies=long(1), DuplicateConflict=false)
    | extend Outcome=iff(DuplicateConflict, "Ambiguous", Outcome)
    | where isempty(_run) or RunId == _run;
let Runs = Events
    | where Kind == "Run" and isnotempty(FlowId) and isnotempty(RunId)
    | summarize RequestRecords=count(), RunVariants=make_set(
        tostring(pack_array(EventTime, Outcome, DurationMs)), 2),
        Conflicts=countif(DuplicateConflict or IdentityConflict or StatusConflict),
        arg_max(EventTime, *) by EnvironmentId, FlowId, RunId
    | extend RunAmbiguous=array_length(RunVariants) > 1 or Conflicts > 0
    | extend Outcome=iff(RunAmbiguous, "Ambiguous", Outcome),
        EligibleDurationMs=iff(not(RunAmbiguous)
            and Outcome in ("Succeeded", "Failed", "Cancelled", "TimedOut"),
            DurationMs, real(null))
    | project-away RunVariants;
```

## Coverage

Run first, including absent categories. Counts are observed telemetry, not
transactional totals. Zero means no observed rows, not verified inactivity.
`RowsBeforeDedup` and `RemovedDuplicates` reconcile span-level deduplication.

<!-- kql:coverage -->
```kusto
let C = Events
    | summarize Rows=count(), RowsBeforeDedup=sum(Copies),
        MissingFlow=countif(isempty(FlowId)), MissingRun=countif(isempty(RunId)),
        MissingSpan=countif(isempty(SpanId)), BadData=countif(MalformedData),
        ConflictingSpans=countif(DuplicateConflict),
        IdentityConflicts=countif(IdentityConflict),
        StatusConflicts=countif(StatusConflict),
        InvalidDurations=countif(InvalidDuration),
        SampledRows=countif(SamplingWeight > 1),
        UnknownSampling=countif(isnull(SamplingWeight)),
        FirstEvent=min(EventTime), LastEvent=max(EventTime),
        FirstIngested=min(IngestedAt), LastIngested=max(IngestedAt),
        MaxObservedLag= max(IngestedAt - EventTime) by Kind;
datatable(Kind:string) ["Run", "Trigger", "Action", "Other"]
| join kind=leftouter C on Kind
| extend Rows=coalesce(Rows, long(0)), RowsBeforeDedup=coalesce(RowsBeforeDedup, long(0))
| extend RemovedDuplicates=RowsBeforeDedup - Rows,
    Evidence=iff(Rows == 0, "No observed rows; export/coverage unverified", "Observed")
| project-away Kind1
| order by Kind asc
```

## Identifier probe

Use only a bounded, at most 50-row sample of technical identifiers. Inspect all
categories. This is not a sufficient proof of universal correlation: follow
with integrity counts over the scoped population and known-run trigger matches.

<!-- kql:identity-probe -->
```kusto
Events
| project EventTime, Kind, FlowId, DataRunId, ParentId, OperationId, SpanId,
    DerivedRunId=RunId, ReportedStatus, Success
| order by Kind asc, EventTime asc
| take 50
```

## Correlation integrity

Run with fallbacks disabled first. Parent-only matching below tests whether
the candidate parent belongs to an observed run of the same flow, without
requiring the fallback to be enabled. Filter RunId only after validation.

<!-- kql:correlation-integrity -->
```kusto
let Known = Runs | project EnvironmentId, FlowId, KnownRunId=RunId;
Events
| join kind=leftouter Known on EnvironmentId, FlowId, $left.ParentId == $right.KnownRunId
| summarize Rows=count(),
    ExplicitRunIds=countif(isnotempty(DataRunId)),
    ParentAgreement=countif(isnotempty(DataRunId) and DataRunId == ParentId),
    ParentDisagreement=countif(isnotempty(DataRunId) and isnotempty(ParentId)
        and DataRunId != ParentId),
    ParentOnlyKnownRun=countif(isempty(DataRunId) and isnotempty(KnownRunId)),
    ParentOnlyUnknownRun=countif(isempty(DataRunId) and isempty(KnownRunId)),
    RequestOperationAgreement=countif(Kind == "Run" and isnotempty(DataRunId)
        and DataRunId == OperationId)
    by Kind
```

## Scope cardinality

Exact cardinalities for budgeting; no approximate `dcount` on execution totals.

<!-- kql:cardinality -->
```kusto
union
    (Runs | summarize by FlowId | summarize Value=count() | extend Metric="Flows"),
    (Runs | summarize Value=count() | extend Metric="IdentifiableRuns"),
    (Events | where Kind in ("Action", "Trigger")
        | summarize by FlowId, Kind, Name, ActionType
        | summarize Value=count() | extend Metric="DependencyGroups"),
    (Events | summarize Value=count() | extend Metric="TimelineRows")
| project Metric, Value
```

## Flow metrics

No top-N before aggregation. Names are latest observed labels, not grouping keys.
Empty duration cohorts have null percentiles and cumulative duration, not zero.

<!-- kql:flow-metrics -->
```kusto
Runs
| summarize ObservedRuns=count(),
    Succeeded=countif(Outcome == "Succeeded"), Failed=countif(Outcome == "Failed"),
    Skipped=countif(Outcome == "Skipped"), Cancelled=countif(Outcome == "Cancelled"),
    TimedOut=countif(Outcome == "TimedOut"), Running=countif(Outcome == "Running"),
    Waiting=countif(Outcome == "Waiting"), Unknown=countif(Outcome == "Unknown"),
    Ambiguous=countif(Outcome == "Ambiguous"),
    DurationSamples=countif(isnotnull(EligibleDurationMs)),
    MedianMs=percentile(EligibleDurationMs, 50), P95Ms=percentile(EligibleDurationMs, 95),
    TotalMs=sum(EligibleDurationMs), arg_max(EventTime, FlowName) by EnvironmentId, FlowId
| extend FailureDenominator=Succeeded + Failed
| extend FailureRatePct=iff(FailureDenominator > 0,
    100.0 * Failed / FailureDenominator, real(null)),
    TotalMs=iff(DurationSamples > 0, TotalMs, real(null))
| project-away EventTime
| order by ObservedRuns desc, FlowId asc
```

## Trend

Only observed buckets are returned. Show absent buckets as unknown coverage,
not interpolated zeroes. Partial last buckets are labelled by their bounds.

<!-- kql:trend -->
```kusto
Runs
| summarize ObservedRuns=count(), Succeeded=countif(Outcome == "Succeeded"),
    Failed=countif(Outcome == "Failed"),
    OtherOutcomes=countif(Outcome !in ("Succeeded", "Failed")),
    DurationSamples=countif(isnotnull(EligibleDurationMs)),
    MedianMs=percentile(EligibleDurationMs, 50), P95Ms=percentile(EligibleDurationMs, 95)
    by BucketStart=bin_at(EventTime, _bucket, _start)
| extend BucketEnd=min_of(BucketStart + _bucket, _end)
| order by BucketStart asc
```

## Run candidates

Count before fetching; partition if more than 5,000 rows. From the complete
result choose latest success, latest failure, and slowest eligible run
independently, retaining exact identifiers. Never use latest ingest time as
execution order.

<!-- kql:run-candidates -->
```kusto
Runs
| project EnvironmentId, FlowId, RunId, EventTime, IngestedAt,
    FlowName, Outcome, DurationMs=EligibleDurationMs, ErrorCode, RunAmbiguous,
    RequestRecords, TriggerType
| order by EventTime desc, RunId asc
```

## Action and trigger metrics

Includes skipped and unknown outcomes. Duration percentiles exclude skipped,
running, waiting, ambiguous, and unknown observations. These are action
instances in the window, not distinct failed runs or connector API requests.

<!-- kql:action-metrics -->
```kusto
Events
| where Kind in ("Action", "Trigger")
| extend EligibleMs=iff(Outcome in ("Succeeded", "Failed", "Cancelled", "TimedOut"),
    DurationMs, real(null))
| summarize Instances=count(), Succeeded=countif(Outcome == "Succeeded"),
    Failed=countif(Outcome == "Failed"), Skipped=countif(Outcome == "Skipped"),
    OtherOutcomes=countif(Outcome !in ("Succeeded", "Failed", "Skipped")),
    MissingRunIds=countif(isempty(RunId)), DurationSamples=countif(isnotnull(EligibleMs)),
    MedianMs=percentile(EligibleMs, 50), P95Ms=percentile(EligibleMs, 95),
    ErrorCodes=make_set_if(ErrorCode, isnotempty(ErrorCode), 10)
    by EnvironmentId, FlowId, Kind, Name, ActionType
| order by Failed desc, Instances desc, FlowId asc, Name asc
```

## Run detail and timeline

Require FlowId and RunId; never use empty values as wildcards here. If there are
multiple run records, show ambiguity instead of selecting an arbitrary outcome.
There is no automatic parent/child graph or fabricated retry sequence.

<!-- kql:run-detail -->
```kusto
Runs
| where isnotempty(_flow) and isnotempty(_run)
| project EnvironmentId, FlowId, RunId, FlowName, EventTime, IngestedAt,
    Outcome, DurationMs=EligibleDurationMs,
    IntervalEnd=EventTime + EligibleDurationMs * 1ms, ErrorCode,
    RunAmbiguous, RequestRecords, TriggerType
```

<!-- kql:timeline -->
```kusto
Events
| where isnotempty(_flow) and isnotempty(_run)
| project EventTime, IntervalEnd, Kind, Name, ActionType, Outcome, DurationMs,
    ErrorCode, SpanId, OperationId, ParentId, RunId, Copies, DuplicateConflict,
    IdentityConflict, StatusConflict
| order by EventTime asc, Kind asc, Name asc, SpanId asc
```
