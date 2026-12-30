# Runtime module boundaries

These proposed target and header names describe the migration boundary. The [component inventory](component-inventory.md) maps the existing code.

```mermaid
flowchart TD
  App[Application and composition root] --> API[mpt_task]
  App --> Flow[mpt_workflow]
  App --> Run[mpt_runtime]
  Flow --> API
  Plan[mpt_planning] --> Flow
  Codec[mpt_codec] --> API
  Run --> Flow
  Run --> Plan
  Run --> Codec
  Run --> IO[mpt_transport]
  Run --> Trace[mpt_profiling]
  MPI[mpt_mpi_transport] --> IO
  MPI --> MPIlib[MPI]
  Local[mpt_local_transport] --> IO
  OMP[mpt_openmp_executor] --> Run
  OMP --> OMPlib[OpenMP]
  Sim[swarm_simulation] --> Legacy[swarm_core]
```

Arrows point from consumer to dependency. The composition root selects optional executors and transports.

| Owner target | Public header area | Ownership |
| --- | --- | --- |
| mpt_task | include/mpt/task/ | Typed handles, type identity and immutable values. Private storage can erase types internally. |
| mpt_workflow | include/mpt/workflow/ | Registry of versioned task descriptors, graph construction and validation before dispatch. Loaders lower into the same graph. |
| mpt_planning | include/mpt/planning/ | Placement inputs, policy interface, cost estimates and plan validity. Algorithm state stays private. |
| mpt_runtime | include/mpt/runtime/ | Run lifetime, execution interface, dependency readiness, results, cancellation and resource admission. |
| mpt_codec | include/mpt/codec/ | Versioned encode and decode contracts and buffers. Registry metadata advertises codec compatibility. |
| mpt_transport | include/mpt/transport/ | Backend-neutral endpoints, message and progress contracts. |
| mpt_local_transport, mpt_mpi_transport | Private backend headers | Local delivery or MPI rank mapping, request ownership and delivery. Composition may use a backend-neutral factory declaration. |
| mpt_openmp_executor | Private executor headers | Shared-memory worker dispatch. OpenMP flags and headers are backend implementation details. |
| mpt_profiling | include/mpt/profiling/ | Trace schema, metrics and sinks. Producers record events through the sink interface. |
| swarm_simulation | Legacy example/private code | Drone fixtures, modeled timing and compatibility. Simulated sleep and link policy stay here. |

## Edge lifetime

A local producer publishes a run-owned immutable value. Readiness bookkeeping releases each consumer after its required predecessors complete. Local consumers acquire shared references, so fan-out does not require serialization. The run settles every result and retains storage for outstanding readers.

For a remote edge, preflight checks the source type, codec version and permitted destination. After the producer completes, the codec emits an owned buffer. The MPI adapter holds send and receive buffers until requests complete. The receiver decodes and publishes the result before releasing dependents. MPI calls and request progress belong to the MPI initialization thread under the v0.3 main-thread policy. OpenMP workers submit work to it through runtime queues.

Cancellation stops new dispatch and signals running user tasks cooperatively. The runtime settles blocked consumers and the transport drains outstanding requests before reclaiming buffers or finalizing. Dropping a result does not end an MPI buffer lifetime.

## Dependency gate

For each new target, review its direct and transitive linked dependencies. Build a standalone translation unit per public task header using only the project's include directory and the standard compiler environment. Compile the sequential example with MPI discovery disabled and inspect its link command for MPI and OpenMP. Keep backend include and link usage private to their owner targets.

A current inspection is available after configuring the legacy project with MPI enabled.

```sh
cmake -S . -B build-inspect -DUSE_MPI=ON --graphviz=build-inspect/targets.dot
rg -n 'swarm_core|executor|MPI::MPI_CXX|OpenMP::OpenMP_CXX' build-inspect/targets.dot
```

The expected graph places MPI beneath `executor` and OpenMP beneath `swarm_core`. A direct `swarm_core -> MPI::MPI_CXX` edge would expose the forbidden dependency in that inspection. With the new targets, apply the same graph traversal from `mpt_task` and the sequential example, and reject any path to MPI or OpenMP.
