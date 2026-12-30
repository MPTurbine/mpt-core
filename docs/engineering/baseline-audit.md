# Specification v0.3 baseline audit

Baseline [`baa634a890408081bdaeeaadda50db43d7ac52d5`](https://github.com/MPTurbine/mpt-core/tree/baa634a890408081bdaeeaadda50db43d7ac52d5), checked out detached with an empty porcelain status. The baseline has a working drone scheduler and MPI simulation. The general-purpose task runtime described by [v0.3](../specification/02-requirements.md) remains a design.

## Reproduce the check

Run from a Linux shell with a clean checkout. The recorded run used a Debian Bookworm container (`node:22-bookworm`), x86-64 WSL2 kernel 6.18.58.1, GCC 12.2.0, CMake 3.25.1, OpenMP 4.5 and Open MPI 4.1.4. The MPI command assumes a root container.

```sh
apt-get update -qq
apt-get install -y -qq cmake openmpi-bin libopenmpi-dev
git clone https://github.com/MPTurbine/mpt-core.git mpt-core-audit
cd mpt-core-audit
git checkout --detach baa634a890408081bdaeeaadda50db43d7ac52d5
git status --porcelain
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j 4
ctest --test-dir build --output-on-failure
./build/scheduler --workflow data/wind_farm_inspection.json --swarm data/swarm_8drones.json --algo heft --threads 4 --out /tmp/audit-schedule.json
timeout 30s mpirun --allow-run-as-root --oversubscribe -np 9 ./build/executor --workflow data/wind_farm_inspection.json --swarm data/swarm_8drones.json --algo heft --threads 4 --time-scale 0.005
```

All build targets completed. CTest passed `scheduler_unit_tests` (1/1, 0.01 s). The scheduler reported 22 tasks, 29 edges, eight drones, a valid HEFT schedule and 56.67 ms predicted makespan. MPI collected 22/22 task reports, with 56.667 ms predicted and 218.340 ms reported model-scaled measured makespan. These are smoke observations from one run. Performance comparisons require controlled repeated runs.

## Wind-farm path

1. Both entry points load the same JSON fixture and swarm through [the loader](../../src/loader.cpp#L159) and [resource loader](../../src/loader.cpp#L403). Graph parsing invokes [DAG validation](../../src/loader.cpp#L155). The fixture describes modeled costs, capabilities and edge sizes.
2. [The scheduler CLI](../../src/scheduler_main.cpp#L97) selects a policy and can write a schedule as JSON. The [HEFT path](../../src/scheduler.cpp#L287) checks its schedule. [The coordinator](../../src/executor_mpi_main.cpp#L193) plans independently from the same fixture and checks the plan through [the schedule validator](../../src/validator.cpp#L10) before dispatch.
3. [Rank zero sends plan messages](../../src/executor_mpi_main.cpp#L226) to individual ranks. Workers [receive and wait for cross-rank dependencies](../../src/executor_mpi_main.cpp#L363), use scheduled timing and modeled work sleeps, and [send placeholder doubles](../../src/executor_mpi_main.cpp#L397). MPI communication occurs during the run. Task computation and application data are simulated.
4. [Workers drain sends and report completion](../../src/executor_mpi_main.cpp#L404). The coordinator reduces rank elapsed times with MPI MAX and collects per-task simulation reports.

## Gap report

| Contract | Status | Evidence or outstanding check |
| --- | --- | --- |
| F01–F02 | Absent | The loader constructs a drone DAG from fixture JSON. Typed task registration and equivalent C++ and JSON port bindings are absent. |
| F03 | Partial | Loader and plan validation exist. Typed binding, codec compatibility and zero worker invocations on invalid graphs remain unverified. |
| F04 | Absent | Schedule entries and reports carry modeled placement and timing. Typed run handles and result isolation are absent. |
| F05 | Partial | Planning and execution are separate targets. Greedy, HEFT and OpenMP GA exist, with validation before the MPI dispatch path. Portable resource and capacity acceptance remains open. |
| F06–F07 | Absent | OpenMP parallelizes scheduling and MPI simulates workers. Cross-rank doubles carry placeholder data. There is no portable real-work output comparison. |
| F08 | Partial | The simulation gates cross-rank tasks on MPI arrival. Immutable fan-out and join result correctness require real values. |
| F09 | Absent | No task exception propagation, blocked dependent futures or cooperative task cancellation. |
| F10 | Partial | Drone capability and bandwidth models exist. Generic CPU slots, memory admission and ready-queue priority remain open. |
| F11 | Partial | The MPI CLI reports modeled timing and scale. A registered real-work execution path and trace mode contract are absent. |
| F12 | Partial | Planning timing, rank elapsed time and task reports exist. Structured run/attempt tracing and serialization timing remain open. |
| Q01 | Partial | The scheduler library has no MPI dependency and links OpenMP publicly. Portable sequential task headers remain open. |
| Q02 | Partial | [Scheduler tests](../../tests/test_scheduler.cpp) cover fixed-generation behavior. The audit reproduced the HEFT fixture once. Cross-environment reproducibility remains unverified. |
| Q03 | Unverified | No oversized payload or constrained fan-out acceptance run was performed. |
| Q04 | Unverified | MPI waits for posted requests on the observed success path. Sanitizer, stress and outstanding-send shutdown tests were outside this run. |
| Q05 | Partial | Scheduler validation and small-graph checks exist. Real execution output parity remains open. |

The fixture successfully loaded, planned, dispatched and completed in simulation. Windows, sanitizer builds, distributed failure behavior and the service contracts were outside this audit.
