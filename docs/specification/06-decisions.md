# 6. Repository decisions and delivery

## ADR 001. Keep one product repository

**Proposed decision.** Keep two existing repositories in the organization. Store the specification in mpt-core/docs/specification. Review a changed contract, implementation and acceptance tests in the same pull request against dev. Release from dev to main.

| Repository | Ownership |
|---|---|
| [.github](https://github.com/mpturbine/.github) | Organization profile, shared contribution guidance, issue and pull request templates. Link to the specification. |
| [mpt-core](https://github.com/mpturbine/mpt-core) | Public C++ API, runtime, schedulers, transports, tests, benchmarks, examples and versioned design decisions |

A separate specification repository becomes useful when multiple independently released implementations consume one normative contract or when formal approval requires a separate access boundary. At that point move the versioned contract and conformance fixtures together to mpt-spec. Keep implementation notes in mpt-core and link to a pinned specification release. Never maintain two editable copies.

| Candidate | Keep here today | Split trigger |
|---|---|---|
| SDK | Public headers in mpt-core | A separately packaged language binding has its own compatibility and release cycle |
| Dashboard | Trace viewer under tools, then mpt-console at independent deployment | It becomes an independently deployed service with a stable management and telemetry API |
| Examples | examples directory | An application gains its own users, releases and domain dependencies |
| Benchmarks | benchmarks directory | A neutral suite compares independent runtimes under separate governance |
| Documentation site | docs directory | A separate publishing team needs independent access or releases |

Large datasets belong in external storage with a manifest, license and checksum in the example. Keep small redistributable fixtures in tests.

## ADR 002. Preserve real and simulated execution

Retain the existing model for repeatable synthetic studies. Introduce real execution behind an explicit executor choice. Never silently fall back to sleeps for an unknown task. Replace domain-specific identifiers at the runtime boundary and keep a compatibility loader for old swarm inputs.

## ADR 003. Prove generality before adding infrastructure

| Gate | Deliverable | Exit evidence |
|---|---|---|
| 1. Contract | Registry, typed graph, validation and sequential reference | F01–F04, Q01. Matrix tiles and image transforms run unchanged against the same runtime. |
| 2. Shared memory | OpenMP executor, existing planners behind interfaces, resource checks | F05, F08–F10, Q02, Q04. An instrumented fork shows overlapping independent work. |
| 3. Distributed memory | Codecs, real MPI transfers and hybrid execution | F06–F07, Q03. Force a remote edge, change input bytes, verify the changed output and test failure propagation. |
| 4. Evidence | Telemetry, simulation separation and reproducible benchmark harness | F11–F12, Q05. Publish raw runs and explain at least one case where distribution loses. |
| 5. Extensions | Online admission, streaming, profiling, retries and rescheduling | N01–N05. Introduce each behind its own tests and review. |

## Review checklist

- Confirm the revised academic scope with the course team and preserve the submitted PDF for history.
- Decide whether MPI launch time belongs in the primary experiment. Publish both cold-start and steady-state numbers if relevant.
- Record supported task and codec versions with each release. Require an acceptance test for every new public guarantee.

## ADR 004. Separate service operation from the optional Console

Keep the coordinator, catalog, management contracts, CLI and embedded SDK in mpt-core. Introduce mpt-console when the web client has an independent build and deployment. The first service milestone covers catalog submission, bounded admission, cancellation and snapshot recovery. Follow with triggers, live revisions and the workflow editor. Track [S01–S07](07-service.md) alongside N01–N05. Worker migration and failover remain separate research work.

## ADR 005. Keep transport independent of task execution

Ship local and MPI adapters in mpt-core. Use a deterministic in-memory adapter in tests. Keep codecs, link-cost estimates and task scheduling independent of the backend. Separate control, payload and telemetry traffic logically while allowing one physical transport. Prefer direct worker transfers when feasible.

Gate new backends on a concrete deployment need and the [transport conformance suite](08-communication.md). A new network medium alone does not justify a new adapter or repository.
