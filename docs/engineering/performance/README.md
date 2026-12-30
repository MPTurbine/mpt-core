# Scheduler and MPI simulation baseline

Run at pre-migration commit `baa634a890408081bdaeeaadda50db43d7ac52d5`. The
[environment record](environment.txt) contains visible CPUs, affinity,
compiler flags and fixture hashes. Runs used Docker Desktop on x86-64 WSL2
with Debian Bookworm, GCC 12.2, Open MPI 4.1.4 and six logical CPUs.
OpenMP used close binding and core places. The MPI fixture used nine ranks
(one coordinator and eight workers), no MPI binding and one scheduler thread.

## Reproduce

From a clean checkout of the baseline commit, use CMake, GCC, Open MPI and
Python 3. Point `BASELINE_RECORD` to an absolute path to this documentation
directory in a separate checkout.

```sh
export OMP_PROC_BIND=close OMP_PLACES=cores
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DUSE_MPI=ON
cmake --build build -j 4
ctest --test-dir build --output-on-failure
mkdir -p /tmp/mpt-baseline
python3 "$BASELINE_RECORD/collect.py" "$PWD/build" /tmp/mpt-baseline
python3 scripts/run_experiments.py --bench-bin ./build/scheduler_bench   --reps 10 --gens 10 --pop 64 --out /tmp/mpt-baseline/synthetic-summary.csv
```

The fixture collector discards two warm-up invocations per configuration. It
measures ten further processes, requires valid scheduler output and checks all
22 completion reports for MPI after its coordinator validation. Scheduler seed
is 42. GA uses population 64 and ten fixed generations. The serial planners use
one thread. The synthetic harness uses the same default seed and GA settings
and emits aggregates. Raw validated samples are from the fixture collector.

## Fixture results

Values are median (minimum–maximum), in milliseconds. The
[fixture CSV](fixture-samples.csv) preserves all 50 measured runs, and the
[synthetic CSV](synthetic-summary.csv) preserves the scheduler harness output.

| Mode | Algorithm | Threads | Scheduler elapsed | Predicted model | Simulation model | Simulation elapsed | Process elapsed |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| scheduler | greedy | 1 | 0.017 (0.014–0.023) | 65.090 (65.090–65.090) | — | — | 2.223 (1.944–2.840) |
| scheduler | heft | 1 | 0.019 (0.018–0.020) | 56.670 (56.670–56.670) | — | — | 1.946 (1.844–2.460) |
| scheduler | ga | 1 | 2.993 (2.922–4.127) | 56.670 (56.670–56.670) | — | — | 4.953 (4.843–7.329) |
| scheduler | ga | 4 | 1.514 (1.355–1.760) | 56.670 (56.670–56.670) | — | — | 3.583 (3.285–3.912) |
| mpi-simulation | heft | 1 | 0.023 (0.020–0.033) | 56.667 (56.667–56.667) | 288.360 (238.760–484.360) | 1.442 (1.194–2.422) | 3601.481 (877.662–8390.898) |

Simulation elapsed is the MPI timing window, recovered by multiplying the
reported model timing by 0.005. Process elapsed also includes launch, startup
and completion overhead. MPI sends one `MPI_DOUBLE` per cross-rank edge
(eight bytes on this platform). The baseline HEFT schedule has 17
such edges, or 136 bytes of simulated dependency payload. Plan and
report messages are separate. Fixture edge sizes are cost-model inputs.

Timer rounding affects the short scheduler measurements. Oversubscribed
ranks, process startup and sleep resolution affect the MPI observations.
These measurements describe scheduling overhead and simulation behavior.
