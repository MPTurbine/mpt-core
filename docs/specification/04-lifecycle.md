# 4. State machines

## Task lifecycle

```mermaid
stateDiagram-v2
    [*] --> Waiting
    Waiting --> Ready: All inputs available
    Waiting --> Blocked: Required predecessor failed or cancelled
    Waiting --> Cancelled: Cancel requested
    Ready --> Dispatched: Worker reserved
    Ready --> Cancelled: Cancel requested
    Dispatched --> Running: Worker starts
    Dispatched --> Failed: Dispatch rejected
    Dispatched --> Cancelling: Cancel requested
    Running --> Succeeded: Output committed
    Running --> Failed: Task error
    Running --> Cancelling: Cancel requested
    Cancelling --> Cancelled: Worker confirms stop
    Cancelling --> Succeeded: Completion won race
    Cancelling --> Failed: Worker reports error
    Blocked --> [*]
    Failed --> [*]
    Cancelled --> [*]
    Succeeded --> [*]
```

The coordinator serializes terminal decisions per task. A task with no predecessors becomes ready at admission. Blocked propagates transitively. Independent work continues after a branch failure. A completed run settles every requested result, including those blocked by an upstream error.

Cancellation is cooperative. A task that ignores its token can delay shutdown. A timeout alone cannot establish that application code has stopped or that an external side effect was rolled back.

The diagram covers a single core attempt. In the retry extension, a failed attempt may create a new attempt with a fresh ID before the logical task fails. Never retry a task with unknown side effects automatically.

## Runtime lifecycle

```mermaid
stateDiagram-v2
    [*] --> Created
    Created --> Starting: Start
    Starting --> Accepting: Workers registered
    Starting --> Faulted: Initialization failed
    Accepting --> Draining: Stop admission
    Accepting --> Faulted: Fatal transport error
    Draining --> Stopped: All work and transfers settled
    Draining --> Faulted: Fatal transport error
    Stopped --> [*]
    Faulted --> [*]
```

Invalid submissions fail individually and leave the runtime accepting. Draining rejects new submissions and finishes admitted work unless cancellation was requested. A task exception is a run-level event. A fatal MPI failure may terminate the entire job. The core makes no recovery guarantee after process loss.

## Behavioral checks

| Scenario | Expected observation |
|---|---|
| Duplicate completion | One result, one release of each dependency and reservation |
| Two parents finish simultaneously | Join enters the ready queue once |
| A branch fails before sending | The join becomes blocked, outstanding receives are resolved or cancelled |
| Cancellation races with a result | Exactly one terminal outcome wins and remains observable |
| Drain with pending transfers | Buffers stay valid until requests complete |
| Queue fills during streaming | Admission policy applies without blocking MPI progress |
