# MPTurbine

**Framework specification · Draft 0.3 · CSE271**

MPTurbine is a C++17 framework for describing computations as typed tasks, connecting their outputs to inputs, and scheduling the resulting graph across CPU threads and MPI processes. Application authors supply the computation. The runtime decides when and where eligible tasks run and delivers their results.

**The portability test** is to take the same registered workflow from a single process to multiple ranks by changing the execution configuration alone. A second, unrelated application must run without editing the scheduler, transport or executor.

## Why build it?

A developer who wants to parallelize a batch of images often ends up writing a queue, splitting work across ranks, matching messages to images and gathering results. A developer computing matrix products needs much of the same machinery. MPTurbine makes those responsibilities reusable while leaving image formats, numerical algorithms and business rules with the application.

## Reading guide

| Document | Question it answers |
|---|---|
| [Scope and examples](01-scope.md) | Who uses the framework and what do they write? |
| [Requirements](02-requirements.md) | What must work, and how do we accept it? |
| [Execution model](03-execution.md) | How does a task reach a worker and return a result? |
| [State machines](04-lifecycle.md) | What happens on failure, cancellation or shutdown? |
| [Scheduling analysis](05-analysis.md) | When is distribution worthwhile and how will we measure it? |
| [Repository decisions and delivery](06-decisions.md) | What lives where and what do we build first? |
| [Service mode and operator control](07-service.md) | How do operators submit, revise and observe live work? |
| [Communication and transport adapters](08-communication.md) | How do workers exchange values and select a route? |

## Relationship to the original proposal

The [original CSE271 proposal](https://github.com/mpturbine/mpt-core/blob/e117f99cb0c9b544660777ba7620985daf5c532c/docs/proposal.pdf) describes a simulated drone swarm. This draft proposes a scope change for review. Keep the scheduling research, hybrid architecture and wind-farm scenario. Generalize drones into workers and make the inspection workflow one application. Keep simulation available for controlled comparisons and label its results separately.

The diagrams and API sketches describe target behavior. This document does not claim implementation, measured performance or instructor approval.
