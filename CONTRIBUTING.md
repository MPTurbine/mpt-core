# Contributing to MPTurbine

Start from up-to-date `dev` and open feature and fix PRs against `dev`. Open
release PRs from `dev` to `main`. Keep each PR focused so reviewers can verify
the behavior and its compatibility impact.

```sh
git switch dev
git pull --ff-only origin dev
git switch -c fix/123-short-description
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DMPT_ENABLE_MPI=OFF
cmake --build build --parallel
ctest --test-dir build --output-on-failure --no-tests=error
```

## C++ changes

Use C++17. Put shared declarations in `include/swarm`, implementations and CLI
entry points in `src`, regressions in `tests` and measurement harnesses in
`benchmarks`. Follow the [runtime boundaries](docs/engineering/module-boundaries.md)
when introducing general-purpose modules.

Use RAII for resources and identify the owner of values, buffers and requests.
Use borrowing only when the owner outlives the borrower. Diagnose invalid input
before dispatch with enough context to identify the faulty item. Settle work and
release resources on failure. Document ownership and synchronization for mutable
state shared across threads. Keep in-flight buffers alive until transport
completion and follow the MPI progress-thread boundary.

Preserve documented CLI flags, schemas and legacy fixtures when changing public
behavior. Explain intentional compatibility changes and update the relevant
[specification](docs/specification/README.md) and
[evidence matrix](docs/engineering/requirements-evidence.md).

## Verification

For MPI changes, repeat the build in a clean directory with
`-DMPT_ENABLE_MPI=ON` and run the nine-rank fixture from the [README](README.md).
Use its separate sanitizer builds for memory and concurrency changes. For a
performance claim, include commands, input, seed, repetitions, environment and
validity checks. Label simulated timings and report a spread with the median.

## Pull requests

- [ ] Use one standalone `Fixes #123` line in the PR description for each
  same-repository issue fully delivered by the change. `Closes` and `Resolves`
  are also supported. Use `Refs #123` for related or partially completed work.
- [ ] Link applicable specification IDs and record build, CTest, smoke or
  benchmark evidence as appropriate.
- [ ] Describe compatibility impact and update affected docs or fixtures.
- [ ] Verify the linked issues closed after the change reached `dev` or `main`.

The issue-closing workflow reads these lines when merged PR commits reach
`dev`. For stacked PRs, keep the closing line on each child and use merge
commits to retain its GitHub merge commit, or copy the closing lines onto the
final integration PR if squashing the stack. GitHub handles closing keywords
natively on `main`, the default branch.
[GitHub's closing keyword rules](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)
