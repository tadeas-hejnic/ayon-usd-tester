# Standalone resolver performance harness

This harness exercises the real C++ resolver and `AyonApi` from a standalone
executable. It does not start Maya, Houdini, or another DCC. The only runtime
dependency is the USD SDK used to build the resolver.

It measures (using the real resolver and AyonCppApi from the external checkout):

- mapping-heavy resolver calls;
- cold, warm, streaming, and mixed AYON URI workloads;
- SDF-format-argument stripping on realistic URI traffic;
- resolver cache hits, misses, inserts, and mapping lookups;
- serial versus batched AYON API resolution;
- p50, p95, p99, minimum, maximum, wall-clock time, throughput, checksums, and
  request counts.

The Python runner starts a local AYON-compatible HTTP server by default. Its
latency is configurable, so a local machine can model a WAN-like AYON round
trip without requiring a DCC or a production server. The server is a controlled
test double, not a substitute for a live-server run.

## Build

Configure this repository against the same standalone USD SDK used for the
resolver and an external resolver checkout. The resolver checkout is a build
dependency only; this repository never writes into it:

```bash
cmake -S . -B build/performance \
  -DUSD_ROOT=/path/to/usd \
  -DAYON_USD_RESOLVER_SOURCE_DIR=/path/to/ayon-usd-resolver \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build/performance --target ayon_resolver_perf -j
```

Initialize the external resolver checkout's submodules before configuring if it
has not been built before:

```bash
git -C /path/to/ayon-usd-resolver submodule update --init --recursive
```

The adapter enables `MACRO_REMOVE_SDF_FORMAT_ARGS=1` for the resolver build so
the generated SDF-argument workload exercises the stripping path. Pass
`-DAYON_USD_TESTER_ENABLE_SDF_ARGS=OFF` when comparing a resolver build with
that feature intentionally disabled.

The resulting executable is usually:

```text
build/performance/resolver-build/ayon_usd_tester_performance/ayon_resolver_perf
```

## Compare two implementations

Build the previous implementation and the candidate implementation into
separate build directories, then run:

```bash
python3 performance/run_benchmark.py \
  --baseline /path/to/old/ayon_resolver_perf \
  --candidate build/performance/resolver-build/ayon_usd_tester_performance/ayon_resolver_perf \
  --scenario resolver \
  --operations 10000 \
  --unique-uris 2000 \
  --hotset 512 \
  --threads 1 \
  --latency-ms 5 \
  --repeats 3 \
  --output performance-results.json
```

The report contains the raw repetitions, medians, and candidate-to-baseline
speedup for wall time and latency percentiles. It also checks every repetition
before aggregation: both builds must resolve the same number of operations and
produce the same checksum before a speedup is reported. The example selects
resolver phases only; run the mapping and API scenarios separately when using
large operation counts. Batch mode uses `batchResolvePathSerial` when the
linked AyonCppApi provides it and falls back to the legacy batch method for
older baseline revisions; compare its request count before treating those
batch timings as an apples-to-apples implementation comparison.

Run only one family when iterating:

```bash
python3 performance/run_benchmark.py --candidate ./ayon_resolver_perf \
  --scenario resolver --phases warm mixed --repeats 5

python3 performance/run_benchmark.py --candidate ./ayon_resolver_perf \
  --scenario api --api-modes serial batch --operations 1000 --latency-ms 80
```

Use `--no-sdf-args` to run the same resolver workload without SDF format
arguments when isolating the argument-stripping optimization.

Each benchmark subprocess has a 900-second timeout by default. Override it
with `--timeout` when intentionally running a larger workload.

## Use a production URI corpus

Pass a newline-delimited URI file captured from a real workload:

```bash
python3 performance/run_benchmark.py \
  --baseline /path/to/old/ayon_resolver_perf \
  --candidate /path/to/new/ayon_resolver_perf \
  --uri-file production-uris.txt \
  --operations 200000 \
  --threads 1 \
  --repeats 5
```

Blank lines and lines beginning with `#` are ignored. Remaining lines must be
`ayon://` or `ayon+entity://` identifiers. The seed and workload parameters
are recorded in the JSON report so a result can be reproduced.
Resolver and mapping scenarios currently require one worker because the
production resolver's shared fallback/cache insertion path has unsynchronized
state; the harness refuses a larger value instead of producing undefined
measurements. For a genuinely cold run with `--uri-file`, provide at least as
many distinct URI lines as `--operations`; generated workloads expand their
corpus automatically for the cold phase.

The JSON report keeps total mock-server requests and also records measured
phase requests. `server_request_delta` uses only the measured phase; the
`server_request_total_delta` diagnostic includes setup and warmup requests.

## Run against a real AYON server

Set the normal `AYON_API_KEY`, `AYON_SERVER_URL`, `AYON_PROJECT_NAME`, and
`AYON_SITE_ID` variables, then add `--live-server`. No credentials are printed
by the runner. Server request counts are unavailable in live mode, so use the
server's own telemetry for request accounting.

```bash
AYON_API_KEY='...' \
AYON_SERVER_URL='https://ayon.example.com' \
AYON_PROJECT_NAME='project' \
AYON_SITE_ID='site' \
python3 performance/run_benchmark.py \
  --live-server --candidate ./ayon_resolver_perf \
  --scenario resolver --uri-file production-uris.txt
```

## Interpreting results

The default mock latency is 20 ms per HTTP request. This is intentional: with
zero latency, batching and caching can look irrelevant even when they matter on
a real network. Test at several latencies, for example 0, 5, 20, 80, and 150
ms. Keep the same URI corpus, seed, operation count, thread count, and server
latency for both builds. A synthetic result establishes a controlled cost
difference; a live-server result establishes whether that difference matters
for a real AYON deployment. The local server speaks HTTP/1.1, so repeated API
requests can exercise connection reuse as well as request batching. Mock runs
remove the resolver's shared Memcached environment variables so unrelated
processes cannot alter cold/warm results.

## Repository adaptation

The harness is intentionally kept separate from the existing DCC smoke-test
CLI. The C++ benchmark is compiled against a resolver checkout supplied through
`AYON_USD_RESOLVER_SOURCE_DIR`; it does not copy resolver sources or modify
that checkout. The Python runner and tests use only the standard library at
runtime. The benchmark remains dependent on a compatible USD SDK, resolver
build, and AyonCppApi checkout, so this repository does not provide a
self-contained binary or replace production AYON validation.
