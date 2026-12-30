# 3. Execution model

## Module boundaries

```mermaid
flowchart TD
    A[C++ application] --> C[Workflow builder]
    B[JSON definition] --> C
    C --> D[Graph validator]
    R[Task registry and codecs] --> D
    D --> E[Scheduler]
    P[Worker profiles] --> E
    E --> V[Plan validator]
    V --> F[Runtime]
    F --> G[Sequential executor]
    F --> H[OpenMP executor]
    F --> I[MPI transport]
    I --> J[Remote worker]
    R --> J
    J --> K[Result store]
    H --> K
    G --> K
    K --> L[Typed futures]
```

| Interface | Responsibility |
|---|---|
| Task and TaskContext | Run application logic with cancellation token, task identity, thread budget and progress reporting |
| Registry and Codec | Resolve a stable task key, validate port schemas and encode or decode values |
| Workflow | Own node identities, parameters, typed ports, dependencies and requested outputs |
| Scheduler | Map validated tasks to eligible workers using cost estimates and constraints |
| Plan validator | Check precedence, resource reservations and placement before execution |
| Runtime | Track dependency counts, dispatch ready tasks, settle results and release resources |
| Executor | Invoke registered code within the allocated resource budget |
| [Transport adapter](08-communication.md) | Move framed messages between endpoints and report local completion or failure |
| [Network cost model](05-analysis.md) | Estimate directed transfer costs for feasible placements |
| Profiler | Record observations and provide versioned cost estimates for subsequent plans |

Keep the task interface typed. Convert to a common internal invocation interface at registration so the runtime can store heterogeneous tasks. No scheduler branches on a business task name.

## Cross-rank dependency

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Producer rank
    participant B as Consumer rank
    participant U as Caller
    A->>C: Advertise task versions and capacity
    B->>C: Advertise task versions and capacity
    C->>B: Install plan and expected input IDs
    C->>A: Dispatch producer with input
    A->>A: Compute and serialize output
    A->>B: Send header and actual output bytes
    B->>B: Validate and decode input
    A->>C: Producer complete
    B->>C: Input available
    C->>B: Dispatch when all dependencies succeed
    B->>B: Execute registered consumer
    B->>C: Return requested result
    C-->>U: Resolve typed future
```

A control completion alone never proves input availability. For each remote edge require both producer success and receipt of the matching value. Either message may arrive first. A failed producer propagates an explicit terminal notice so a receiver cannot wait forever.

## Transport and ownership

- Use a versioned envelope containing run ID, node ID, revision, attempt, edge or port ID, type and schema version, payload length and message kind. Use bounded MPI tags for message kinds and match identities inside the envelope.
- Check length limits before allocation. Use bounded chunks for large values and reserve progress capacity for control messages. Keep send buffers alive until MPI request completion.
- Same-process consumers share immutable inputs where possible. Release a value after its last consumer, pending transfer and retained result handle release it.
- In hybrid mode one MPI main thread per rank owns communication under MPI_THREAD_FUNNELED. Check the provided level at startup. Worker threads exchange commands and completions through thread-safe queues. Keep the progress loop active while compute runs.
- Count CPU slots per host, including coordinator work. Avoid nested parallel regions consuming the same cores twice. Report rank placement and effective thread counts.

The portable core assumes compatible application versions and trusted workers. A worker missing an implementation is ineligible. If no compatible placement exists, reject the graph before starting.
