# 7. Service mode and operator control

**Proposed extension · Draft 0.3**. A developer defines an operation once. An operator can then launch it on demand, attach a trigger or revise pending work without rebuilding the application. Workers run only compatible, registered code.

## Who runs the coordinator?

One logical coordinator owns admission, task state and placement for each running job. It can share a machine with a worker. A dedicated server is optional.

| Deployment | Coordinator | Workers | Trade-off |
|---|---|---|---|
| Embedded application | Host process | Local executor or ranks in the same job | The runtime follows the application's lifetime. |
| Single-machine service | Rank 0 | Other local ranks | Useful for development. Reserve cores for progress and control. |
| Ground station | Rank 0 on the station | Remote compute nodes representing drones | Preferred inspection demo. The station stays available throughout the job. |
| Worker-hosted service | Rank 0 on a participating node | Other ranks and optionally a local compute pool | Saves a host but shares capacity and failure risk. |

Rank 0 is assigned at launch. There is no automatic election or failover. Closing the Console leaves the job running. Losing the coordinator can end the job. The initial MPI backend admits new tasks to a fixed set of ranks. A missed heartbeat marks a worker suspect and does not prove its task stopped. Rejoining workers and recovery after rank loss require separate transport and recovery work.

```mermaid
flowchart TD
    A[Operator Console] --> C[Management API]
    B[SDK or CLI] --> C
    C --> D[Coordinator command queue]
    D --> E[Admission and scheduling]
    D --> F[State and event log]
    F --> G[Event stream]
    G --> A
    E --> H[Worker A]
    E --> I[Worker B]
    H -->|Output bytes| I
```

The API submits commands to the coordinator. Only the MPI main thread issues MPI calls. Large values move through the data plane. The [transport contract](08-communication.md) defines control, data and telemetry traffic and their saturation policies. The Console exchanges metadata, asset references and authorized previews. Application code can use the embedded runtime without an HTTP service.

## From a definition to a live submission

The developer registers an implementation and publishes its catalog entry. The coordinator checks worker advertisements for compatible versions and codecs. A catalog entry describes how to construct a valid instance. It does not transfer executable code.

```json
{
  "type": "image.resize.v1",
  "inputSchema": {
    "type": "object",
    "additionalProperties": false,
    "required": ["assetId", "width"],
    "properties": {
      "assetId": {"type": "string", "minLength": 1},
      "width": {"type": "integer", "minimum": 1, "maximum": 8192}
    }
  },
  "outputType": "image.asset.v1",
  "capabilities": {"cancellable": true, "checkpointable": false, "idempotent": true}
}
```

The Console generates controls from this schema. An operator selects an accessible image and sets the width. A client sends the following instance to `POST /v1/tasks` with an idempotency key.

```json
{
  "type": "image.resize.v1",
  "input": {"assetId": "IMG-2841", "width": 1280},
  "priority": "high",
  "deadlineAfterMs": 500,
  "timeoutMs": 2000
}
```

The coordinator checks permissions, schema, asset access, worker eligibility and queue capacity. On acceptance it returns HTTP 202 with run ID, task ID, revision and admission time. Repeating the same key and payload within its retention window returns the original submission. A changed payload with that key returns 409. Report invalid inputs as 422 and saturated admission as 429 with a retry hint.

The soft deadline runs from admission through result availability. The execution timeout starts at worker start and requests cooperative cancellation. A task can finish late and still return a valid result. The operator sees lateness separately from success. No hard real-time guarantee applies.

## Triggers and online scheduling

| Trigger | Semantics |
|---|---|
| Immediate or scheduled | Submit now or release once at a specified UTC instant. |
| Periodic | Materialize bounded instances at an interval. Default to skipping missed ticks and recording the count. |
| Event | Deduplicate by source and event ID before admission. |
| Stream | Apply a capacity limit by count and bytes per source. |
| Conditional | Evaluate a declared predicate on a completed output and append a validated branch. Bound repeated inspections by an explicit limit. |

A trigger is a template. Editing it changes future instances. Disabling it stops new instances and leaves accepted work intact. A dynamic graph may append nodes referencing existing handles in the same run. Reject cycles, missing inputs and dependencies added to started work.

Use Greedy, HEFT or budgeted genetic search for static plans. For new arrivals first filter by dependencies, capacity, registry compatibility and resource constraints. Within a priority class prefer earliest deadline, then admission order. Age waiting tasks to limit starvation. Choose the eligible worker with the earliest estimated finish including input transfer. Replan only unstarted work. A high-priority arrival cannot preempt arbitrary running code.

Default to blocking a cooperative producer or rejecting an API request when full. An explicitly lossy stream may drop oldest, drop newest or retain only the latest pending value per source. Batching groups compatible inputs under size and wait limits. Count rejected, skipped, expired and dropped items separately. Never block the MPI progress thread on admission.

## Live editing

| State | Allowed command | Effect |
|---|---|---|
| Waiting or ready | Edit inputs, placement, dependencies, priority or deadline | Validate the affected graph and commit a new revision atomically. Preserve the previous revision if validation fails. |
| Dispatched or running | Change a soft deadline, request cancellation or request replacement | Preserve active inputs. Wait for confirmation before replacement. |
| Running with checkpoint support | Pause and resume or migrate | Require an acknowledged checkpoint and compatible destination before releasing the original placement. Deferred beyond the first service release. |
| Terminal | Rerun | Create a new task linked to its predecessor. Keep the original result and history immutable. |

Use a revision precondition on edits. A stale edit returns 412 with the current revision. Serialize edits with dispatch and completion. A replacement is a new revision of the same logical task. Attempts within a revision have distinct IDs. Downstream tasks wait for the accepted revision.

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Rejected: Invalid or stale edit
    Proposed --> Committed: Pending task validated
    Proposed --> AwaitingStop: Active replacement accepted
    AwaitingStop --> Committed: Prior attempt safely stopped
    AwaitingStop --> Conflict: Prior result committed first
    AwaitingStop --> Uncertain: Worker unreachable
    Uncertain --> Conflict: Operator reconciliation
    Committed --> [*]
    Rejected --> [*]
    Conflict --> [*]
```

This state machine tracks the edit request. The [task lifecycle](04-lifecycle.md) tracks execution. A confirmed stop alone cannot undo external effects. Require explicit reconciliation for uncertain effects before rerunning. If a successful result wins, preserve it and require a separate rerun. Ignore older revision or attempt messages for scheduling while retaining audit evidence.

## Console and API boundary

| View | Reads and actions |
|---|---|
| Overview and workers | Capacity, utilization, heartbeats, queue depth, compatible types, throughput and deadline misses |
| Catalog and workflow editor | Generate forms, bind typed ports, validate dependencies, save versioned templates and launch runs |
| Tasks and live graph | Inspect state, revision, placement and errors. Apply permitted commands and show their confirmed outcomes. |
| Timeline and performance | Show worker intervals, critical path, measured versus estimated duration, communication and planner costs. Separate simulated runs. |

Proposed endpoints under `/v1` include GET catalog, workers, tasks, runs/{id}/snapshot and events, POST tasks, workflows, workflows/{id}/runs and tasks/{id}/cancel, and PATCH tasks/{id}. Retry requires an eligible idempotent operation and an attempt budget. The server revalidates all actions. Viewers read authorized metadata, operators manage permitted runs and administrators configure policies. Audit actor, command, target, revision, timestamp and outcome. Avoid storing raw inputs in the audit log.

```mermaid
sequenceDiagram
    participant UI as Console
    participant API as Management API
    participant C as Coordinator
    participant W as Worker
    UI->>API: Submit registered task
    API->>C: Validate and admit
    C-->>UI: Accepted via API with task ID
    C->>W: Dispatch revision 1
    W-->>C: Started
    C-->>API: Append sequenced event
    API-->>UI: Stream task started
    UI->>API: Reconnect with last sequence
    API-->>UI: Replay events or request snapshot
```

Read a consistent snapshot with a run-scoped sequence watermark. Subscribe by SSE after that watermark. Deduplicate old sequence numbers. On a gap replay missing events. If retention expired, refresh the snapshot. Coalesce utilization samples separately from task transitions. A disconnected viewer never delays execution.

## Acceptance scenarios

| ID | Verify |
|---|---|
| S01 | Launch one registered graph embedded and through the service. Compare outputs. Close the Console mid-run and verify completion on reconnect. |
| S02 | Register a second task type. Render its form without frontend changes. Reject an invalid width, inaccessible asset and unauthorized edit before dispatch. |
| S03 | Submit a task while a static graph runs. Verify eligible placement, a missed deadline and correct reporting of a late result. |
| S04 | Race two edits against dispatch. Accept at most one revision for the same precondition. Inject an old completion and verify the join runs once. |
| S05 | Flood a bounded stream. Verify queue limits, per-policy counts and continued MPI progress. Disable its trigger and drain accepted work. |
| S06 | Disconnect a viewer past event retention. Recover via snapshot and verify counts against the coordinator. |
| S07 | Lose contact during replacement. Verify no duplicate dispatch and no automatic claim of successful cancellation or rank recovery. |
