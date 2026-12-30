# Specification v0.3 evidence matrix

[Baseline audit](baseline-audit.md) records manual observations and the CTest run at `baa634a`. Source inspection establishes code presence. Status applies to the full v0.3 contract. No full generic contract passed its acceptance boundary at this baseline. The implemented legacy HEFT example is evidence within partial F05.

| ID and source | Delivery phase | Status | Baseline evidence | Planned verification |
| --- | --- | --- | --- | --- |
| [F01](../specification/02-requirements.md) | M1 | planned | — | Compile unrelated typed workloads and test closure preflight |
| [F02](../specification/02-requirements.md) | M1 | planned | — | Compare C++ and JSON port bindings |
| [F03](../specification/02-requirements.md) | M1 | partial | [Loader DAG validation (source)](baseline-audit.md) | Test typed port, registry and codec preflight before invocation |
| [F04](../specification/02-requirements.md) | M2 | planned | — | Verify run identity and typed failure propagation |
| [F05](../specification/02-requirements.md) | M6 | partial | [HEFT plan and MPI smoke (manual)](baseline-audit.md) | Prove interchangeable planning and dispatch rejection |
| [F06](../specification/02-requirements.md) | M7 | planned | — | Compare outputs across all execution modes |
| [F07](../specification/02-requirements.md) | M5 | planned | — | Change a remote payload and verify decoded output |
| [F08](../specification/02-requirements.md) | M2 | partial | [MPI dependency waits (source)](baseline-audit.md) | Verify immutable fan-out and single join invocation |
| [F09](../specification/02-requirements.md) | M2 | planned | — | Inject exceptions and drain independent branches |
| [F10](../specification/02-requirements.md) | M6/M8 | partial | [Drone speed and link estimates (source)](baseline-audit.md) | Test worker eligibility, admission and priority |
| [F11](../specification/02-requirements.md) | M7 | partial | [MPI timing summary (manual)](baseline-audit.md) | Verify real execution and explicit mode tracing |
| [F12](../specification/02-requirements.md) | M7 | partial | [MPI report collection (manual)](baseline-audit.md) | Correlate measurements with run, task, attempt and worker |
| [Q01](../specification/02-requirements.md#quality-constraints) | M1 | partial | [Legacy core dependencies (source)](baseline-audit.md) | Compile a sequential task example without backend dependencies |
| [Q02](../specification/02-requirements.md#quality-constraints) | M7 | partial | [Fixed-generation scheduler suite (automated)](baseline-audit.md) | Repeat fixed runs and report timing-budget runs separately |
| [Q03](../specification/02-requirements.md#quality-constraints) | M4/M5 | planned | — | Exercise graph, frame and in-flight limits |
| [Q04](../specification/02-requirements.md#quality-constraints) | M3/M5 | unverified | — | Run sanitizers, stress and shutdown checks |
| [Q05](../specification/02-requirements.md#quality-constraints) | M7 | partial | [Schedule validator suite (automated)](baseline-audit.md) | Check output parity before timing |
| [N01](../specification/02-requirements.md#follow-on-contracts) | M8 | deferred | — | Check submission handle ownership and drain boundary |
| [N02](../specification/02-requirements.md#follow-on-contracts) | M8 | deferred | — | Flood queues and check soft deadline accounting |
| [N03](../specification/02-requirements.md#follow-on-contracts) | M11 | deferred | — | Measure held-out prediction and migration |
| [N04](../specification/02-requirements.md#follow-on-contracts) | M11 | deferred | — | Check retry budget and stale completions |
| [N05](../specification/02-requirements.md#follow-on-contracts) | M11 | deferred | — | Test pending replan and recovery-capable backend separately |
| [S01](../specification/07-service.md) | M9/M10 | deferred | — | Compare service and embedded output on reconnect |
| [S02](../specification/07-service.md) | M9/M10 | deferred | — | Validate new catalog parameters and permissions |
| [S03](../specification/07-service.md) | M9 | deferred | — | Verify online placement and late results |
| [S04](../specification/07-service.md) | M9/M10 | deferred | — | Race revisions against dispatch |
| [S05](../specification/07-service.md) | M9 | deferred | — | Verify stream limits and progress under load |
| [S06](../specification/07-service.md) | M9/M10 | deferred | — | Recover viewer state after retention expires |
| [S07](../specification/07-service.md) | M11 | deferred | — | Verify loss and replacement semantics |
| [T01](../specification/08-communication.md) | M4/M5 | planned | — | Compare local, virtual and MPI outputs |
| [T02](../specification/08-communication.md) | M5 | planned | — | Verify direct worker payload routing |
| [T03](../specification/08-communication.md) | M4 | planned | — | Test alternative routing or rejection before dispatch |
| [T04](../specification/08-communication.md) | M4 | planned | — | Test fragmentation and frame size bounds |
| [T05](../specification/08-communication.md) | M4 | planned | — | Check cancellation progress under pressure |
| [T06](../specification/08-communication.md) | M4 | planned | — | Inject notices out of order and check deduplication |
| [T07](../specification/08-communication.md) | M4 | planned | — | Verify retained buffers through retry and drain |
| [T08](../specification/08-communication.md) | M6 | partial | [Modeled communication cost (source)](baseline-audit.md) | Measure placement crossover against link cost |

When a PR changes implementation or verification, update the affected row with a source, test or experiment link and the remaining gap. Label evidence as automated, manual or source inspection. Update normative wording only in the specification. Keep stable IDs and review the evidence change alongside implementation.
