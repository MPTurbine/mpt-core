# 2. Requirements and acceptance

Each core requirement needs an automated check or a recorded experiment. The identifiers remain stable when the wording changes.

| ID | Core contract | Acceptance evidence |
|---|---|---|
| F01 | Support typed classes, named functions and local closures | Two unrelated workloads compile against the same public headers. A local closure runs locally and fails distributed preflight. |
| F02 | Build one graph representation from C++ and versioned JSON | Equivalent definitions produce identical port bindings and outputs. |
| F03 | Validate before dispatch | Reject duplicate IDs, unknown types, missing ports, cycles, incompatible codecs and infeasible resources with a node-specific error. Worker invocation count stays zero. |
| F04 | Expose a run handle and typed results | Concurrent runs of one graph have distinct IDs. A failed result reports the originating node and error. |
| F05 | Separate planning from execution | Greedy, HEFT and OpenMP genetic search produce plans checked for dependency ordering, placement and capacity. Invalid plans never dispatch. |
| F06 | Support sequential, OpenMP, MPI and hybrid execution | Run the same portable graph in all modes. Compare each output against a sequential reference. |
| F07 | Move actual values across ranks | Force a producer and consumer onto different ranks. Verify decoded content, payload byte count and downstream output after changing the input. |
| F08 | Enforce dependencies and fan-out | In a diamond graph, both readers see the original immutable output. The join runs once after both complete. |
| F09 | Handle failure and cooperative cancellation | Inject a task exception. Its dependents become blocked, independent branches finish, all futures settle and the job drains. |
| F10 | Accept placement constraints and scheduling hints | Enforce CPU slots, declared memory budget and eligible workers. Prefer higher priority on an otherwise equal ready queue. |
| F11 | Record real execution and simulation separately | Real runs invoke the registered implementation. Model sleeps appear only in simulation. Trace mode and time units on every run. |
| F12 | Export run and task telemetry | Recover queue, compute, serialization, transfer and planning measurements from a trace keyed by run, task, attempt and worker. |

The [transport conformance checks T01–T08](08-communication.md) refine F05–F12 and Q01–Q04. Core delivery covers local and MPI execution plus a deterministic test adapter. Additional transports remain optional.

## Quality constraints

| ID | Constraint | Verification |
|---|---|---|
| Q01 | Application code is independent of MPI and OpenMP APIs | Build a sequential example without linking MPI. Inspect public task headers for transport dependencies. |
| Q02 | Reproducible experiments | Fixed inputs, seed, tie-breaks and generation count reproduce the plan for a fixed configuration. Record timing-budget runs separately. |
| Q03 | Bounded resources | Set limits for graph size, payload and in-flight bytes. Oversized input fails cleanly. A constrained fan-out completes without exhausting the pool. |
| Q04 | Concurrency safety | Run a thread sanitizer where supported, repeat stress tests and probe shutdown with outstanding sends. No unresolved requests or double completions. |
| Q05 | Correctness before speed | Compare exact integer results and application-defined floating-point tolerances. Reject speedup claims for mismatched outputs. |

## Follow-on contracts

| ID | Capability | Acceptance boundary |
|---|---|---|
| N01 | Dynamic submission and futures | Accept tasks referencing existing handles. Reject foreign-run handles and submissions after drain starts. |
| N02 | Streaming and soft deadlines | At capacity, block or reject according to explicit policy. Count dropped frames only when the caller opts in. Report deadline misses. |
| N03 | Adaptive costs, rescheduling and work stealing | Reassign only eligible, unstarted work. Compare prediction error on held-out runs and count migration bytes. |
| N04 | Timeouts, retries and caching | Retry only explicitly idempotent work within a budget. Cache only declared pure outputs keyed by task version, inputs and parameters. Ignore stale completions. |
| N05 | Runtime changes | Replan pending tasks on a new workflow, a changed link or a gracefully withdrawn worker. Test actual process loss separately with a recovery-capable backend. |

Later research includes rank-failure recovery, GPU placement, language bindings, external workers and checkpoint migration. None is a prerequisite for proving the core.

Service mode and the optional operator Console are specified in [S01–S07](07-service.md). These extend the online runtime and remain outside the core benchmark milestone.
