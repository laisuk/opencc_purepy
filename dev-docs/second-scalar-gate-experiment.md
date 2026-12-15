# Exact second-scalar prefix filter

The filter is enabled for the plain and punctuation S2T unions, which also
serve the first round of S2TW and S2TWP. Each cached union builds a set of
two-code-point prefixes from its effective merged dictionary. At the first
eligible multi-code-point probe, the indexed matcher checks the prefix once
per position. A miss skips the remaining multi-code-point probes and preserves
the single-code-point lookup. A hit leaves longest-match ordering and
replacement selection to the existing length index and precedence-aware map.

## Results

Phase 2 compared the retained design with the indexed matcher at
`458edde5f9e5dff9208cf889601a493bd70fa51e` on Windows with CPython 3.13.17.
The local Simplified Chinese literary fixture, `ChangFeng_Simp.txt`, contained
1,108,590 code points and 212,438 ranges. The table gives median paired
reductions in elapsed time over five warmed trials. The native pool measurements
used four workers and included pool startup and task transfer.

| Configuration | Serial | Serial with punctuation | Pool | Pool with punctuation |
| --- | ---: | ---: | ---: | ---: |
| S2T | 28.3% | 25.5% | 6.5% | 4.6% |
| S2TW | 17.5% | 20.8% | 1.2% | 2.0% |
| S2TWP | 18.8% | 20.6% | 5.7% | 0.2% |
| T2S control | 1.7% | 0.1% | 2.9% | −2.2% |

Seven follow-up pairs on the final code put the punctuation-enabled S2TWP
pool median at 4.8% faster. A separate probe count for serial S2T fell from
2,447,232 to 481,442 multi-code-point dictionary lookups, an 80.3% reduction.
An early version slowed short ASCII-only calls. The retained version sends
ASCII-only text through the existing matcher. Eleven paired short-input
trials on the final code measured 0.8–2.3% slower ASCII-only calls and
8.5–25.3% faster Chinese, mixed, and supplementary-rich calls across the
S2T family.

Each enabled union held 34,084 prefixes and retained about 2.81 MiB of
additional traced Python allocations. A converter using both punctuation
modes can hold both sets. Across seven fresh-process pairs per mode,
the first short S2T conversion cost about 5 ms more and isolated conversion
plan construction cost about 6 ms more. One serial literary conversion
recovered the startup cost in this workload.

The serialized pool task grew by about 220 KiB. Isolated serialization of
one representative task across punctuation modes took about 8–11 ms more
to encode and 7–8 ms more to decode. These figures are per task and include
the existing text, ranges, and union payload.

## Compatibility and limits

All timed output hashes matched the baseline. Regression coverage exercises
custom append and override, merged-slot precedence, punctuation, multi-round
conversion, supplementary characters, isolated surrogate code points, empty
replacements, range boundaries, and pickling. The set uses Python `str`
code points directly. ASCII-only input, string subclasses, and legacy unions
use the existing matcher. The filter uses Python 3.7-compatible operations
and preserves the serial fallback for Pyodide/Emscripten and WASI. The
indexed-path tests passed on Python 3.7. Native multiprocessing was exercised
on Windows.

The timings cover one host, one Python performance build, one literary fixture,
and four short inputs. Pool results varied between trials, including in the
ungated T2S control. The memory figures measure retained Python allocations,
and the isolated serialization timings use one representative task. No timing
measurements were taken on Pyodide or WASI.
