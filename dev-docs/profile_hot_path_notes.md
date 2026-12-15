# s2t hot-path profiling

Measured on Windows with the repository's `.venv` Python 3.8.10.
Input: `../tests/sample_hans.txt`, 7,735 Unicode characters / 22,047 UTF-8 bytes.
See `profile_hot_path_results.txt` for hashes, timing ranges, and cProfile output.

Run from the repository root:

```powershell
.venv/Scripts/python.exe tests/profile_hot_path.py
```

The harness reads input before timing, warms dictionary/index caches, and
interleaves 15 batches of 30 conversions per candidate. Reported times are
unprofiled per-conversion medians. cProfile runs separately for 100 baseline
conversions; its timings include substantial instrumentation overhead.

| Experiment | Median ms | Time reduction from baseline |
| --- | ---: | ---: |
| Existing conversion | 7.115 | — |
| Inline the two min comparisons | 6.328 | 11.1% |
| Use starter directly for length-one lookup | 7.406 | -4.1% |
| Both changes | 6.575 | 7.6% |
| Cached descending lengths per starter | 4.241 | 40.4% |

Baseline throughput is approximately 1.09 million characters/second;
cached lengths achieve approximately 1.82 million characters/second.
One initialization took 23.90 ms, followed by a first s2t call of 18.45 ms.
These cold timings are single observations, not repeated cold-start medians.

## Findings

`convert_union_indexed` and its built-in callees account for 99.6% of profiled
conversion time. Per conversion there are approximately 25,046 candidate
dictionary lookups, 25,046 bit_length calls, and 11,716 min calls.
The Python loop's own work accounts for roughly 66% of profile time, dictionary
get for 14.5%, and min and bit_length for about 7% each. Substring slicing and
bit arithmetic are included in the loop's own time, not individually measured.
Configuration dispatch/cache handling is negligible.

The sample is below the 10,000-character threshold, so delimiter segmentation
and multiprocessing are not exercised. These measurements cannot justify
changing their thresholds or behavior.

## Suggested refinement

The strongest experiment replaces per-position mask trimming, highest-bit
selection, bit clearing, and ord/BMP-array lookup with a dictionary from starter
character to descending distinct key lengths. The main loop then iterates those
lengths, skips lengths exceeding the remaining input or nonzero union cap, and
looks up each candidate until the first match. This preserves greedy longest
matching and leaves replacement precedence to the existing merged map.

For production, build this index in `StarterUnion.build_starter_index`, alongside
or in place of the current indexes, and document how index validity relates to
dictionary mutation. The experiment deliberately uses a closure cache retaining
union references; this is a benchmarking implementation, not a recommended
production cache. Memory cost and index construction overhead have not been
measured. Retaining both index representations would add memory.

A smaller change is replacing both min calls with explicit comparisons:

```python
cap_eff = cap_here if cap_here < remaining else remaining
if global_cap and cap_eff > global_cap:
    cap_eff = global_cap
```

The benchmark's inline variant uses a conditional expression for the second
comparison too. The guarded assignment above is a follow-up variant to measure.
The direct character-lookup shortcut alone regressed, so do not assume reducing
one-character slicing is beneficial when it adds a branch to every probe.

All five paths passed 1,900 equivalence comparisons: every supported config,
punctuation on/off, Simplified and Traditional samples, small edge strings,
and 100 seeded synthetic dictionaries with empty replacements, astral starters,
long keys, matching collisions, and restricted global caps. This is differential
validation against current behavior, not independent proof of OpenCC correctness.

Before integrating cached lengths, extend validation to larger segmented input,
custom dictionary workflows, and multiple supported Python versions. Results
here describe Python 3.8 and this corpus; gains on other runtimes and inputs may
differ. No production conversion code was changed.

The larger-input follow-up is in `profile_large_hot_path_notes.md`. It measures
the 1.1-million-character corpus, the 10,000-character boundary, multiprocessing,
and a single-loop candidate preserving delimiter boundaries.
