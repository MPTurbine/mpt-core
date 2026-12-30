# Task Scheduling for Drone Swarms using OpenMP / OpenMPI

See the [framework specification](docs/specification/README.md) for the proposed general-purpose runtime and operator Console. The sections below describe the drone-swarm implementation.

CSE271 Project — Galala University (Prof. Hany Ammar)  
Authors: Mahros M. El-Qabasy, Sherif M. Haredy, Yousef Nabih

A hybrid C++17 implementation of the proposal, requirements, and design specifications:
- **Program 1 (`scheduler`) — OpenMP Shared-Memory Scheduler**: Reads a DAG workflow (`workflow.json`) and swarm description (`swarm.json`), validates acyclicity and constraints (`F1`), optionally coarsens fine-grained linear chains, runs **Greedy**, **Serial HEFT**, and **Parallel OpenMP Genetic Search** (anytime with HEFT serial floor, thread-local scratch arrays, cache-line padding, and deterministic `RNG(seed, gen, idx)`), and validates every schedule (`B1`). No networking or MPI dependency.
- **Program 2 (`executor`) — OpenMPI Graph-Shaped Distributed Executor**: Rank 0 acts as Coordinator (calling Program 1 and dispatching plans point-to-point with `MPI_Send`, never `MPI_Bcast`). Ranks `1..M` act as drones, exchanging data along every cross-drone DAG edge using `MPI_Isend` / `MPI_Irecv` behind a swappable `ILinkModel` (`F5`), timed with `MPI_Barrier` + `MPI_Wtime` + `MPI_Reduce(MAX)`. Reports end-to-end makespan (`t_sched + M_exec`, `P5`), MPI/runtime overhead, and cost-model error.

---

## Project Layout

```
drone_swarm_scheduler/
├── CMakeLists.txt
├── Makefile
├── proto/swarm_protocol.proto       # Optional Protobuf plan/report schema
├── data/
│   ├── wind_farm_inspection.json    # Sample workflow (PC_Design.pdf p.5 schema)
│   └── swarm_8drones.json           # Sample 8-drone heterogeneous swarm
├── include/swarm/
│   ├── json.hpp                     # Zero-dependency JSON parser
│   ├── model.hpp                    # T=(V,E), R, Schedule, Config
│   ├── loader.hpp                   # F1 loader, validator, coarsener, generator
│   ├── validator.hpp                # B1 schedule validator
│   ├── scheduler.hpp                # F3 Greedy, HEFT, Parallel OpenMP GA
│   └── link_model.hpp               # F5 swappable ILinkModel interface
├── src/
│   ├── loader.cpp
│   ├── validator.cpp
│   ├── scheduler.cpp
│   ├── scheduler_main.cpp           # Program 1 CLI (OpenMP)
│   └── executor_mpi_main.cpp        # Program 2 CLI (OpenMPI)
├── benchmarks/
│   ├── bench_main.cpp               # Zero-dependency CSV benchmark (mean, 95% CI, p95/p99, speedup)
│   └── bench_google.cpp             # Google Benchmark harness (Pseudocode 5)
├── tests/
│   └── test_scheduler.cpp           # Unit tests + brute-force optimum + B1/B3/B5 checks
└── scripts/
    └── run_experiments.py           # Python run automation & statistics (F7)
```

---

## Running on Ubuntu (Linux)

### 1. Install Dependencies
```bash
sudo apt update
sudo apt install -y build-essential cmake openmpi-bin libopenmpi-dev python3
# Optional (for Google Benchmark, ThreadSanitizer, and hardware counters):
sudo apt install -y libbenchmark-dev linux-tools-common linux-tools-generic
```

### 2. Build Both Programs (CMake)
```bash
cmake -B build -DCMAKE_BUILD_TYPE=Release -DMPT_ENABLE_MPI=ON
cmake --build build -j$(nproc)
```
The default (`MPT_ENABLE_MPI=OFF`) builds `swarm_core`, `scheduler`,
`scheduler_bench` and `test_scheduler` without discovering MPI. These scheduler
targets currently require OpenMP. Set `MPT_ENABLE_MPI=ON` to add `executor`
and require MPI C++ at configure time. Set `USE_GBENCH=ON` independently to
add `bench_google` and require Google Benchmark.

Migrate commands from `USE_MPI` to `MPT_ENABLE_MPI`. An existing build tree
can still use `USE_MPI` alone. If both options are set, their boolean values
must agree. Use a fresh build directory or pass `-UUSE_MPI` to remove the
legacy cache entry.

### 3. Run Unit Tests (B1, B3, B5, Brute-Force Optimum)
```bash
ctest --test-dir build --output-on-failure
```

### 4. Run Program 1 (OpenMP Scheduler)
Pin threads to cores for reproducible locality and timing:
```bash
export OMP_PROC_BIND=close
export OMP_PLACES=cores

# Run on sample wind-farm inspection workflow
./build/scheduler --workflow data/wind_farm_inspection.json \
                  --swarm data/swarm_8drones.json \
                  --algo all --threads 4 --budget-ms 50 --out schedule.json

# Synthetic graph with coarsening and fixed generations (deterministic P3 test)
./build/scheduler --kind windfarm --tasks 100 --drones 8 --coarsen-ms 10 \
                  --algo all --threads 4 --gens 30 --fixed-gens
```

### 5. Run Program 2 (OpenMPI Graph-Shaped Executor)
Remember: total MPI ranks = `1 coordinator + M drones` (e.g., `-np 9` for 8 drones):
```bash
mpirun -np 9 ./build/executor \
  --workflow data/wind_farm_inspection.json \
  --swarm data/swarm_8drones.json \
  --algo ga --threads 4 --time-scale 0.005

# With distributed graph topology declaration + PING/PONG liveness check
mpirun -np 9 ./build/executor --tasks 50 --drones 8 --algo heft \
  --use-dist-graph --ping-check --time-scale 0.005 --deadline-ms 180
```
*(If running inside a container/root environment, add `--allow-run-as-root --oversubscribe`.)*

### 6. Benchmarks, Automation, ThreadSanitizer & `perf`
```bash
# Built-in CSV benchmark sweep (N={50,100,200}, M={8,16}, P={1,2,4,8})
python3 scripts/run_experiments.py --bench-bin ./build/scheduler_bench --reps 10 --gens 30 --out results.csv

# ThreadSanitizer race-freedom check (B4)
cmake -S . -B build-tsan -DCMAKE_BUILD_TYPE=Debug -DUSE_TSAN=ON
cmake --build build-tsan --parallel
ctest --test-dir build-tsan --output-on-failure

# Optional hardware counter profiling with perf
perf stat -e cycles,instructions,cache-misses,branch-misses \
  ./build/scheduler --tasks 200 --drones 16 --algo ga --threads 4 --fixed-gens --gens 30
```

---

## Diagnostic builds

Use separate directories so compiler and instrumentation settings are isolated.

```bash
cmake -S . -B build-normal -DCMAKE_BUILD_TYPE=Debug
cmake --build build-normal --parallel
ctest --test-dir build-normal --output-on-failure

cmake -S . -B build-asan -DCMAKE_BUILD_TYPE=Debug -DUSE_ASAN=ON
cmake --build build-asan --parallel
ctest --test-dir build-asan --output-on-failure

cmake -S . -B build-tsan -DCMAKE_BUILD_TYPE=Debug -DUSE_TSAN=ON
cmake --build build-tsan --parallel
ctest --test-dir build-tsan --output-on-failure
```

Warnings apply to project targets. Sanitizers are opt-in and mutually exclusive.
These options support GNU and Clang on Linux with the corresponding sanitizer
runtime installed. Other toolchains fail at configure time when requested.
ThreadSanitizer depends on a compatible kernel address layout and OpenMP runtime.
OpenMP runtimes without supported synchronization instrumentation can produce
misleading race diagnostics. Retain failures with compiler, kernel and runtime
versions, and require a supported configuration before treating a run as
race-freedom evidence. On Debian Bookworm x86-64 under WSL2 kernel
6.18.58.1, GCC 12.2.0 with libgomp built the TSan targets, but CTest stopped
before test execution with `FATAL: ThreadSanitizer: unexpected memory mapping`.
Normal and ASan Debug CTest each passed 1/1 on that host.

## Running on Windows

You have **two** clean options on Windows:

### Option A (Recommended): WSL2 + Ubuntu
WSL2 runs native Linux OpenMPI (`mpirun`) with the best compatibility for both OpenMP and OpenMPI.
1. Open **PowerShell as Administrator** and run:
   ```powershell
   wsl --install -d Ubuntu
   ```
2. Restart if prompted, open the **Ubuntu** terminal, unzip the project (e.g., `unzip drone_swarm_scheduler.zip`), and follow the exact **Ubuntu** commands above.

### Option B: Native Windows (Visual Studio / MSVC + Microsoft MPI)
1. Install **Visual Studio 2022** (with *Desktop development with C++*), **CMake**, and **Microsoft MPI (MS-MPI)**:
   - Download both `msmpisetup.exe` and `msmpisdk.msi` from Microsoft's official MS-MPI release page and install both.
2. Open **x64 Native Tools Command Prompt for VS 2022** inside the project folder:
   ```bat
   cmake -B build -G "Visual Studio 17 2022" -A x64 -DMPT_ENABLE_MPI=ON
   cmake --build build --config Release
   ```
3. Run Program 1 (OpenMP Scheduler):
   ```bat
   set OMP_PROC_BIND=close
   set OMP_PLACES=cores
   .\build\Release\scheduler.exe --workflow data\wind_farm_inspection.json --swarm data\swarm_8drones.json --algo all --threads 4 --out schedule.json
   ```
4. Run Unit Tests:
   ```bat
   .\build\Release\test_scheduler.exe
   ```
5. Run Program 2 (MS-MPI Executor, `9` ranks = `1` coordinator + `8` drones):
   ```bat
   mpiexec -n 9 .\build\Release\executor.exe --workflow data\wind_farm_inspection.json --swarm data\swarm_8drones.json --algo ga --threads 4 --time-scale 0.005
   ```
6. Run Benchmarks:
   ```bat
   python scripts\run_experiments.py --bench-bin .\build\Release\scheduler_bench.exe --reps 10 --gens 30 --out results.csv
   ```

---

## Requirements Traceability

| Req | Where Implemented |
|---|---|
| **F1** Graph ingestion, validation & coarsening | `src/loader.cpp` (`load_workflow_json`, `validate_task_graph`, `coarsen_task_graph`) |
| **F2** Resource model `R` & drone removal | `include/swarm/model.hpp`, `src/loader.cpp` (`load_resource_json`, `remove_drone`) |
| **F3** Greedy, HEFT, Parallel OpenMP GA | `src/scheduler.cpp` |
| **F4** MPI graph-shaped dispatcher & executor | `src/executor_mpi_main.cpp` |
| **F5** Swappable latency + bandwidth link model | `include/swarm/link_model.hpp` (`ILinkModel`, `SoftwareLinkModel`) |
| **F6** Monitor / PING-PONG / epoch hook | `src/executor_mpi_main.cpp` (`--ping-check`, `epoch` fields) |
| **F7** Benchmark & stats harness | `benchmarks/bench_main.cpp`, `benchmarks/bench_google.cpp`, `scripts/run_experiments.py` |
| **P1–P3** Time budget, HEFT floor, speedup | `src/scheduler.cpp`, `benchmarks/bench_main.cpp` |
| **P5** End-to-end makespan (`t_sched + M_exec`) | `src/scheduler_main.cpp`, `src/executor_mpi_main.cpp` |
| **B1** Schedule validator | `src/validator.cpp` |
| **B3** Deterministic RNG `(seed, gen, idx)` | `src/scheduler.cpp` (`make_rng_seed`), verified in `tests/test_scheduler.cpp` |
| **B4** Race-freedom (ThreadSanitizer) | `cmake -S . -B build-tsan -DCMAKE_BUILD_TYPE=Debug -DUSE_TSAN=ON
cmake --build build-tsan --parallel
ctest --test-dir build-tsan --output-on-failure` / `cmake -DUSE_TSAN=ON` |
| **B5** Anytime budget expiry fallback | `src/scheduler.cpp` (HEFT computed first) |
