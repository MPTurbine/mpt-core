# 1. Scope and examples

## Actors

| Actor | Provides | Receives |
|---|---|---|
| Application developer | Task implementations, type identifiers, codecs and optional cost hints | Typed handles, results, failures and timings |
| Workflow author | Registered task names, parameters and input bindings | A validated plan or a diagnostic naming the faulty binding |
| Operator | Executor, placement limits, process count and thread budget | Run status, resource usage and per-worker traces |
| Researcher | Fixed workloads, seeds, baselines and repetitions | Reproducible comparisons of planning and execution |

## One graph, several execution modes

An inspection application decodes an image, computes two independent features and joins them in a report. The graph permits overlap after grayscale conversion. The runtime may still keep both consumers on one worker if moving the image costs more than the overlap saves.

```mermaid
flowchart TD
    A[Decode image] --> B[Grayscale]
    B --> C[Gaussian blur]
    B --> D[Histogram]
    C --> E[Edges]
    E --> F[Inspection report]
    D --> F
```

Illustrative C++17 API. The application supplies the image types and algorithms.

```cpp
class Blur : public mpt::Task<GrayImage, GrayImage> {
public:
    GrayImage execute(const GrayImage& image,
                      mpt::TaskContext& ctx) override {
        ctx.check_cancelled();
        return gaussian_blur(image);
    }
};

mpt::Workflow graph;
auto pixels = graph.add<Decode>(image_bytes);
auto gray = graph.add<Grayscale>(pixels);
auto smooth = graph.add<Blur>(gray);
auto edges = graph.add<Edges>(smooth);
auto hist = graph.add<Histogram>(gray);
auto report = graph.add<Report>(edges, hist);

mpt::Runtime runtime(config);
auto run = runtime.execute(graph);
auto result = run.get(report);
```

A task handle describes a future value. Building the graph never executes the task. A run owns its results so the same graph can be reused. A multi-input task declares an ordered input tuple. Each incoming edge binds a specific port. Control-only dependencies impose ordering without a data transfer.

## Registration and configuration

Register classes and named free functions with stable versioned keys. A local lambda may capture owned values. Arbitrary closures, raw pointers, open files and process-local handles cannot cross ranks. A distributed function needs a registered implementation on every eligible worker and codecs for every exchanged type.

A workflow author can express the same bindings in JSON. This smaller example uses a named input supplied by the host.

```json
{
  "version": 1,
  "inputs": {"photo": "bytes.v1"},
  "tasks": [
    {"id": "pixels", "type": "image.decode.v1", "inputs": {"data": "$photo"}},
    {"id": "gray", "type": "image.gray.v1", "inputs": {"image": "pixels.out"}},
    {"id": "smooth", "type": "image.blur.v1", "inputs": {"image": "gray.out"}}
  ],
  "outputs": ["smooth.out"]
}
```

Only allowlisted task keys resolve. Configuration cannot load arbitrary code or shell commands. The first release assumes trusted application binaries and a trusted MPI job. It provides no sandbox for hostile plugins.

## What counts as a task?

A task consumes declared inputs and produces a typed value or an error. The framework can schedule a matrix tile, image, simulation step or risk calculation. It cannot infer how to split an opaque function. The author exposes independent tiles or batches. An entire computation wrapped in one task offers no task-level parallelism.

For matrix multiplication, create one task per output tile using the corresponding row and column blocks. Join tiles by coordinates. For inspection, use one branch per image and aggregate by image ID. Neither task needs to call MPI.

## Submission modes

| Mode | Semantics | Delivery |
|---|---|---|
| Static DAG | Validate and freeze the complete graph before scheduling | Core |
| Dynamic | Submit work while running, referencing existing handles only | Next |
| Streaming | Admit bounded batches from continuous sources with backpressure | Next |

Soft deadlines guide scheduling. Hard real-time guarantees, drone flight control, automatic code distribution and transparent recovery from a lost MPI rank are outside the core.
