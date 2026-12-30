# Component reuse inventory

This inventory follows the [v0.3 baseline audit](baseline-audit.md) and [ADR 002](../specification/06-decisions.md). The dispositions apply to migration. The existing swarm programs remain the regression baseline.

| Component | Disposition | Boundary |
| --- | --- | --- |
| [Model](../../include/swarm/model.hpp) | Adapt | Retain indexed adjacency as private planner storage. Give workflow nodes, typed ports and worker IDs independent identities. Keep drone speed, cost and queue representations in the legacy adapter. |
| [Loader](../../src/loader.cpp) | Adapt | Reuse graph walk and cycle rejection. Isolate drone JSON, fixture generation and cost-based coarsening. A general loader resolves versioned registry keys and named ports before lowering. |
| [Validator](../../src/validator.cpp) | Adapt | Preserve dependency timing and worker overlap checks. Add separate workflow validation for typed ports and placement feasibility, with plan validation at dispatch. |
| [Scheduler](../../src/scheduler.cpp) | Adapt | Keep Greedy, HEFT and OpenMP GA policy implementations behind a planner input/output boundary. Cost and predicted placement are policy inputs. Runtime readiness comes from actual completion. |
| [Link model](../../include/swarm/link_model.hpp) | Isolate | Keep latency plus bytes divided by bandwidth as a simulation estimator. Transport owns actual delivery and completion. Optional jitter uses mutable RNG and requires explicit concurrency ownership. |
| [Scheduler CLI](../../src/scheduler_main.cpp) | Keep | Preserve legacy inputs and schedule output as reproducible examples. A generic host owns runtime configuration and registration. |
| [MPI executor](../../src/executor_mpi_main.cpp) | Replace for real execution | Keep simulation as a comparison target. Carry forward point-to-point dispatch and request lifetime lessons. Real execution needs registered functions and encoding of actual values. |
| [Fixtures](../../data) and [tests](../../tests/test_scheduler.cpp) | Keep | Keep wind-farm workflow, heterogeneous swarm and generated graphs. Add unrelated typed workloads in later milestones. |

## Policy and mechanism

Legacy planner arrays use dense zero-based drone positions. MPI maps each position to rank plus one, with rank zero reserved for coordination. The generic registry and workflow should address stable worker identifiers. The MPI adapter owns translation to ranks.

Modeled compute cost divides base task milliseconds by a scalar drone speed. Link delays come from pairwise latency and bandwidth plus declared edge size. Placement policies may consume these estimates. Worker readiness, resource admission and completion tracking belong to the runtime.

The MPI simulator sends a placeholder double for each remote dependency and uses sleeps for compute and link timing. Real data edges refer to typed producer ports and consumer bindings. Codecs and transport move encoded bytes, and workers execute task implementations. A control edge adds ordering without a payload.

## Two workflows through one model

| Step | Matrix tile | Inspection |
| --- | --- | --- |
| Register | Named tile multiplication and accumulation with a versioned tile type | Decode, grayscale, blur, histogram, edges and report with versioned image and feature types |
| Bind | Workflow inputs feed multiply nodes. The merge node binds intermediate tiles by input port. | Grayscale output feeds blur and histogram. Report binds edges and histogram to separate ports. |
| Validate and lower | Check shape in task inputs, port types in workflow validation and graph acyclicity before building planner adjacency. | Resolve codecs and bound types, validate fan-out and reject cycles before lowering. |
| Plan | Use modeled tile cost, tile size and eligible workers as placement estimates. | Use estimated image/feature sizes and worker capabilities to consider co-location. |
| Execute | Run multiplication after tile inputs resolve and accumulate after all partial tiles complete. | Share the immutable grayscale output with both readers and run the report once both branches complete. |

The baseline can represent both shapes as cost-and-byte DAGs and test placement ordering. Typed bindings, shape diagnostics, immutable results, actual encoded transfer and task invocation need the general runtime.

## Regression invariants

Preserve fixture IDs and dependency structure, DAG rejection rules, placement validity, predecessor finish plus communication timing, and worker queue non-overlap. Keep fixed-seed, fixed-generation behavior and the HEFT makespan floor for GA. Keep the MPI simulation fixture's nine-rank topology and completion report count as a smoke check. Explicitly label its metrics as simulation.
