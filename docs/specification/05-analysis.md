# 5. Scheduling and experimental analysis

## Research question

When does spending more time on planning reduce total time to a correct result? The comparison must include planning, communication and result collection. A shorter estimated schedule can lose to a cheaper planner.

| Policy | Decision rule | Main risk |
|---|---|---|
| Greedy | Assign the next eligible task to the earliest predicted finish | Short-term decisions delay a critical branch |
| HEFT | Rank by upward cost and insert into the earliest feasible worker gap | Poor transfer estimates distort placement |
| Parallel genetic search | Start with a feasible HEFT incumbent and evaluate candidate plans using OpenMP | Search overhead exceeds execution savings |
| Dynamic policy, later | Re-evaluate eligible pending work using observed capacity | Migration and unstable estimates create churn |

## Worked placement example

Assume an input already resides on A. Its next task takes 12 ms on A or 5 ms on B. B is idle. Moving 8 MB over a 500 MB/s link costs 16 ms plus 1 ms startup. Assume negligible encoding and a small final result.

| Choice | Calculation | Finish from now |
|---|---|---|
| A idle | 0 + 12 | 12 ms |
| B idle | 1 + 16 + 5 | 22 ms |
| A busy for 15 ms | 15 + 12 | 27 ms |

Prefer A when idle and B when A is busy for 15 ms. These are illustrative assumptions. If the result must return to A, charge that transfer too. Model overlapping transfers and busy intervals explicitly when supported.

## Estimation loop

```mermaid
flowchart TD
    A[Task key and input size] --> B{Matching profile available?}
    B -->|Yes| C[Estimate from prior observations]
    B -->|No| D[Use hint or calibration sample]
    C --> E[Compare feasible placements]
    D --> E
    E --> F[Execute real task]
    F --> G[Record compute and transfer times]
    G --> H[Update profile for future work]
    H --> B
```

Group observations by task version, input size range, worker class and thread allocation. Separate cold-start measurements from warm estimates. Record encode, transport and decode separately. Evaluate on held-out inputs. Preserve the profile snapshot used by each benchmark.

## Benchmark protocol

1. Fix the dataset checksum, application version, compiler flags, machine topology, worker placement, rank count, thread budget and seed. Record whether ranks share a machine.
2. Verify a known output with a sequential reference. Repeat correctness checks for every configuration. Include a chain, fork/join, wide graph, uneven task costs and large cross-rank values.
3. Cross executor mode with scheduling policy. Hold the plan fixed to isolate execution scaling. Hold the executor fixed to compare planner quality. Measure OpenMP search speedup separately with the same population and generation count.
4. Warm up, then run at least ten measured repetitions per configuration as a starting protocol. Randomize configuration order. Retain raw samples, median and spread. Collect more samples before reporting tail percentiles.
5. Measure end-to-end wall time on the caller from submission through final result availability. Report setup separately. For a synchronized execution interval reduce local elapsed durations with MPI_MAX. Never subtract absolute timestamps from different machines or add overlapping spans.
6. Compare fixed total work for strong scaling and fixed work per worker for weak scaling. Publish slowdowns and failures. Keep synthetic costs and scaled sleeps in separate reports.

| Metric | Definition |
|---|---|
| Speedup | Sequential wall time divided by parallel wall time for equivalent work |
| Efficiency | Speedup divided by allocated CPU cores, counted once |
| Prediction error | Absolute difference between predicted and measured execution divided by measured execution for nonzero durations |
| Imbalance | Maximum worker busy time divided by mean busy time for a nonempty run |
| Throughput | Successful outputs per wall second |
| Deadline miss rate | Late or expired submissions divided by submissions with deadlines |

A measured-minus-predicted residual includes model error, operating-system effects and runtime costs. Directly instrument communication before attributing the residual to MPI.
