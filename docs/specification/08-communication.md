# 8. Communication and transport adapters

**Draft 0.3 · Proposed contract.** A task consumes typed inputs and produces typed outputs. The runtime resolves their locations. An adapter moves messages between logical endpoints. Application tasks never need a rank, socket, network address or transport-specific header.

## Choosing an adapter

| Adapter | Purpose | Boundary |
|---|---|---|
| `LocalTransport` | Core, single process | Deliver events locally and share immutable values through the local result store. No MPI dependency. |
| `MPITransport` | Core, fixed MPI job | Map endpoints to ranks, support direct transfers and progress nonblocking requests on the MPI main thread. |
| `InMemoryTransport` | Tests only | Connect virtual endpoints through deterministic queues. Exercise real codecs, bounded capacity, reordering and injected faults without a cluster. |
| `GrpcTransport` | Candidate for service deployments | Define discovery, reconnection and application acknowledgements before advertising these capabilities. |
| TCP, interprocess shared memory or custom adapter | Future, driven by a deployment need | Implement the same contract and run the same conformance suite. |

Wi-Fi, Ethernet and cellular access affect reachability and measured link costs. Changing the access network alone does not require a new MPTurbine adapter. A proprietary non-IP radio may need one. Check that the selected backend can actually reach each required peer.

## Three logical planes

```mermaid
flowchart TD
    O[Operator Console] -->|Commands| C[Coordinator]
    C -->|Placement and cancellation| A[Worker A]
    C -->|Placement and cancellation| B[Worker B]
    A -->|Encoded task output| B
    A -->|Completion| C
    B -->|Input acknowledged| C
    A -.-> T[Telemetry collector]
    B -.-> T
    T -.-> O
```

| Plane | Traffic | Saturation policy |
|---|---|---|
| Control | Registration, plans, cancellation, heartbeats, acknowledgements and terminal decisions | Reserve queue capacity and progress opportunities. Never silently discard a state transition. |
| Data | Images, tiles, tensors and other task values | Bound in-flight bytes, use receiver credits and chunk large values. Backpressure producers when credit runs out. |
| Telemetry | Utilization samples, transfer counters and diagnostic traces | Coalesce samples or drop low-priority diagnostics with counters. Recover authoritative lifecycle events from the coordinator log. |

These planes can share one MPI backend. The service API and SSE stream terminate at the management boundary. A browser never joins the MPI job. Control messages must still progress when data credits are exhausted.

## Adapter contract

Illustrative C++17 declarations. Message bytes contain an already encoded frame. The runtime owns the codec and the mapping between a task and its ports.

```cpp
#include <cstddef>
#include <cstdint>
#include <variant>
#include <vector>

namespace mpt {
using Endpoint = std::uint64_t;
using Ticket = std::uint64_t;
enum class Plane { Control, Data, Telemetry };
struct Frame {
    Plane plane;
    std::vector<std::byte> bytes;
};
struct Capabilities {
    bool dynamic_membership, peer_to_peer, ordered_delivery;
    bool reconnect, zero_copy, broadcast;
    std::size_t max_frame_bytes;
};
enum class Rejection { Busy, TooLarge, Unreachable, Stopped };
struct Received { Endpoint from; Frame frame; };
struct Sent { Ticket ticket; };
struct Failed { Ticket ticket; Rejection reason; };
using Event = std::variant<Received, Sent, Failed>;

class ITransport {
public:
    virtual ~ITransport() = default;
    virtual void start() = 0;
    virtual Capabilities capabilities(Endpoint peer) const = 0;
    virtual std::variant<Ticket, Rejection>
        try_send(Endpoint peer, Frame&& frame) = 0;
    virtual std::vector<Event> poll(std::size_t event_budget) = 0;
    virtual void stop() = 0;
};
}
```

1. Start once, resolve peers and check required capabilities before dispatch. Initialization failure rejects the run. Inject the adapter at runtime creation. Keep it fixed until shutdown.
2. On rejection the caller retains the frame. Retry a busy send after progress and within the run budget. On acceptance the adapter owns the frame until local completion. Give every accepted send a unique live ticket.
3. Poll fairly across planes without waiting for an application task. While the backend remains operational each ticket produces one local success or failure. Local success releases the buffer. Only a validated receiver acknowledgement establishes input availability.
4. Stop admission, drain or explicitly fail outstanding transfers, settle requests and then stop the adapter. A fatal MPI failure can terminate the job before any further events are observed.

Capabilities describe a specific peer path. Ordered delivery applies within one source, destination and plane. Never assume ordering across planes. Zero-copy and broadcast are optional optimizations. Reconnection alone establishes neither membership recovery nor safe replay of a task. If direct transfer is unavailable, choose a compatible placement or a configured relay and charge both hops. Reject infeasible plans before dispatch.

## Moving a dependency

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Producer
    participant B as Consumer
    C->>B: Expect edge and reserve bounded capacity
    C->>A: Assign producer and destination
    A->>B: Offer schema and encoded length
    B-->>A: Grant bounded credit
    loop Until value is complete
        A->>B: Send indexed chunk
        B-->>A: Return credit as buffer space frees
    end
    A-->>C: Producer succeeded
    B->>B: Validate and decode complete value
    B-->>C: Input ready for this revision
    C->>B: Start after all dependencies succeed
```

The two completion notices may arrive in either order. The coordinator tracks each edge by run, producer, revision, attempt, output port and consumer binding. A duplicate acknowledgement cannot release a join twice. Reject stale chunks, conflicting duplicates, invalid offsets and oversized declarations before committing a value. Cancellation releases credits and drains outstanding messages safely.

For a local edge, retain an immutable value handle while any reader needs it. For a remote edge, select a mutually supported codec and schema version before execution. A serializer converts application values to bytes. A transport frames and moves those bytes. Protocol Buffers, explicitly specified binary layouts and application codecs are possible. Raw C++ object memory, pointers and ABI-dependent layouts are invalid wire formats.

Include protocol version, plane, logical transfer identity, type and codec versions, total length, chunk offset and chunk length in the envelope. Apply limits to the decoded size as well as the encoded length. MPI uses bounded tags for message kinds. The full identity travels in the envelope. See [execution and ownership](03-execution.md) for the thread and buffer rules.

## Build and extension boundary

Proposed build switches are `MPT_ENABLE_MPI` and, once implemented, `MPT_ENABLE_GRPC`. A local build with MPI disabled must compile without MPI headers or libraries. Keep public transport contracts under `include/mpturbine/transport/`, backend code under `src/transport/` and the deterministic adapter under test support. Keep the network estimator separate from message delivery.

To add a backend, implement the interface, declare conservative capabilities, register an adapter factory, and run the tests below. The same registered portable workflow should require only deployment and executor configuration changes. The scheduler consumes route costs and capabilities without naming an adapter.

## Conformance checks

| ID | Acceptance test |
|---|---|
| T01 | Build the local example without MPI installed. Run the same portable graph locally, through virtual endpoints and across MPI ranks. Compare against a sequential reference. |
| T02 | Force a remote edge between two workers. Change input bytes and verify downstream output. Check that the coordinator receives control messages without relaying the intermediate payload. |
| T03 | Simulate a peer without direct routing. Verify a costed alternative or preflight rejection. Reject incompatible codec versions before any task starts. |
| T04 | Limit the frame size, send a larger value and verify exact reconstruction. Reject a declared length above the run limit without allocating that length. |
| T05 | Exhaust data credits and flood telemetry. Confirm cancellation and acknowledgements progress, queue limits hold and dropped samples are counted. |
| T06 | Deliver local send completion before receiver acknowledgement. Reorder and duplicate notices and inject a stale revision. The consumer starts exactly once with the accepted input. |
| T07 | Reject a busy send, retry with the retained frame and drain during an active transfer. Verify each accepted ticket settles once and buffers survive until completion. |
| T08 | Vary transfer costs while keeping compute estimates fixed. Verify the placement crossover in the [worked example](05-analysis.md) and record the selected route. |
