# Proposed migration sequence and M1 entry criteria

The migration follows [ADR 001–005](../specification/06-decisions.md). Use
the [baseline audit](baseline-audit.md), [fixture and timing record](performance/README.md),
[component inventory](component-inventory.md), [runtime boundaries](module-boundaries.md)
and [requirements evidence](requirements-evidence.md) during review.

## Compatibility decisions for review

- Keep the wind-farm and swarm fixtures, cost model and schedule output as the academic regression baseline. Existing inputs continue through the legacy loader.
- Keep modeled sleeps and placeholder payloads in the simulator. Use an explicit executor selection for real execution. An unknown typed task produces a diagnostic.
- Introduce public C++17 task and graph headers alongside the swarm API. Keep MPI and OpenMP headers out of the typed task contract.
- Start real execution locally. Introduce the in-memory test transport and MPI adapter behind the transport contract as separate increments. Select transport explicitly at the composition root.
- Preserve existing scheduler and executor CLI entry points and flags. Treat a change to legacy input or output as a separately reviewed compatibility change.

## Delivery order and rollback

| Increment | Prerequisite | Regression evidence | Rollback point |
| --- | --- | --- | --- |
| M1 task and graph contract | Approve boundaries and baseline checks | Compile both examples, compare C++ and JSON bindings, reject invalid graphs before invocation | Revert the new graph targets and examples independently of swarm targets |
| M2 sequential execution | M1 typed graph and registry | Execute both graphs and verify outputs, failure propagation and separate run results | Disable the new runtime entry point and retain graph validation |
| M3 shared memory | Sequential output reference | Compare output and verify overlap, resource limits and supported concurrency checks | Keep sequential executor as the reference path |
| M4 transport contract | Versioned codec and value ownership reviewed | Exercise frame limits, progress, credits and retained buffers with the in-memory adapter | Retain the local executor and disable remote adapter selection |
| M5 MPI execution | M4 contract and sequential reference | Force a cross-rank edge, change input bytes, check the downstream output and drain outstanding requests | Keep MPI simulation and local real execution available separately |
| M6–M7 scheduling and comparison | Portable executors and valid reference output | Verify placement, latency crossover, output parity and reproducible measurements | Keep prior verified placement and executors available |

The legacy benchmark and diagnostics track can continue alongside M1. Transport
conformance can proceed once codec and ownership contracts are reviewed, without
waiting for shared-memory performance work. The service and optional Console
remain on the later M9 and M10 tracks. Rank-loss recovery remains a separate
resilience concern.

## First M1 deliverable

Introduce a versioned task registry and a typed graph builder with ordered input
ports. Lower a versioned JSON definition and its equivalent C++ graph into the
same bindings. Return node- and port-specific diagnostics for unknown tasks,
duplicate IDs, missing or incompatible bindings, and cycles. Verify validation
invokes zero tasks. Named functions and typed task classes should use the same
registry contract. Reject local closures in distributed preflight as specified.

For matrix tiles, bind two tile inputs to each multiplication and ordered
partial tiles to the accumulator. For inspection, bind the decoded image to
grayscale, give blur and histogram the same grayscale producer port, and bind
both branches to the report. Compare the built graph and binding diagnostics
for the C++ and JSON versions. Execution and output comparisons follow in M2.

## Evidence and review status

- Clean build and scheduler CTest are recorded in the audit. The baseline record provides the fixture commands and raw samples.
- The build workflow is on dev. [Hosted build evidence](https://github.com/MPTurbine/mpt-core/actions/runs/52840910114) was queued when this proposal was prepared. Issue #11 remains open pending a passing run.
- The inventory and boundary walkthroughs cover the matrix and inspection examples. Before implementation, review type identifier versioning, immutable value ownership and diagnostic format. OpenMP runtime instrumentation and MPI progress remain later verification risks.
- Reviewer decision is pending. Record approval or requested amendments here together with passing hosted evidence before closing M0.
