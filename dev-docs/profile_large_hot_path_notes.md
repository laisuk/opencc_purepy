# Larger-corpus delimiter profiling

Run `.venv/Scripts/python.exe tests/profile_large_hot_path.py` from the repository
root. Production conversion code is unchanged. Raw data and serial cProfile
results are in `../tests/profile_large_hot_path_results.txt`.

Python 3.8.10, Windows. `../tests/ChangFeng_Simp.txt` contains 1,108,590 characters
after text-mode newline normalization (3,288,254 bytes on disk, 3,266,624 bytes
when the normalized input is re-encoded). Input reading is outside measurement.
Dictionary and candidate indexes are warmed. Building the candidate length
index took 10.97 ms in one observation.

Serial rows use five randomized interleaved trials. The stock automatic path
uses three trials afterward, including new Pool startup and serialization on
each call. Small differences are sensitive to timing variation.

| Conversion path | 10,000 chars, ms | 100,000 chars, ms | Full corpus, ms |
| --- | ---: | ---: | ---: |
| Existing whole-text loop, serial | 9.52 | 92.42 | 1,042.13 |
| Existing delimiter split, serial | 9.48 | 89.12 | 1,024.60 |
| Existing loop, precomputed ranges, serial | 8.64 | 84.77 | 948.54 |
| Inline min comparisons, split, serial | 8.35 | 78.80 | 894.32 |
| Cached lengths, whole text, serial | 6.19 | 56.45 | 644.88 |
| Cached lengths, per-segment calls, serial | 6.23 | 59.53 | 683.61 |
| Cached lengths, single loop respecting boundaries, serial | 5.72 | 52.79 | 607.19 |
| Stock s2t automatic path | 9.46 | 92.52 | 577.36 |

The full corpus produces 212,438 inclusive segments, averaging 5.22 characters;
the longest is 33 characters. Building ranges took 41.92 ms in one unprofiled
observation. Precomputed ranges exclude that work and allocation pressure and
are diagnostic only. Range allocation can also affect garbage collection, so
median differences need not equal the isolated splitter timing.

## Implications for the refactor

1. Delimiter splitting alone gives the original loop a small benefit here:
   about 1.7% on the full corpus. The 9,999- and 10,000-character prefixes do not
   show a compelling timing discontinuity. These results do not establish a
   better universal splitting threshold.
2. Cached lengths continue to help. Keeping separate segment calls reduces
   full-file serial time by about 33.3%.
3. The strongest serial candidate combines cached lengths with one loop over
   inclusive delimiter end positions. It limits matches to each segment while
   avoiding the range list, segment substring creation, 212,438 conversion
   calls, and per-segment joins. Its median is 40.7% below the existing serial
   split path and 11.2% below cached lengths with per-segment calls. Candidate
   words are still sliced for dictionary lookup.
4. Multiprocessing helps here. Stock s2t meets both thresholds (>1,000 segments
   and >=1,000,000 characters), uses up to four workers, and takes about 577 ms
   including Pool creation. The optimized serial path takes 607 ms, so these
   data do not support removing multiprocessing. Optimized worker code and
   added index serialization have not been measured. Recheck the crossover
   after integration before changing the parallel threshold.
5. Preserve delimiter boundaries and short-text whole-string behavior. All
   paths happen to produce identical output for this corpus, but custom keys
   can cross punctuation. The harness demonstrates `汉，字` becoming `CROSS`
   in whole-text conversion versus `H，Z` after inclusive splitting. Changing
   where segmentation applies can therefore change conversion behavior.

All timed outputs matched the existing segmented output at each corpus size.
The boundary-aware candidate also passed 198 checks across every config and
both punctuation settings, testing each union round on empty input, mixed
Unicode/punctuation, and the 10,000-character prefix. The custom phrase crossing
a delimiter also matched the existing segmented behavior.

cProfile was applied to serial paths because profiling the parent process
would omit multiprocessing workers' conversion work. Profiled times include
instrumentation overhead; use the unprofiled table for throughput comparisons.
The single-loop candidate reduces total calls from about 10.46 million to
5.15 million. For production, attach the length index to StarterUnion and
preserve dictionary precedence and cache lifecycle. The closure cache in the
experiment is not intended for production use. Memory cost and other supported
Python versions remain unmeasured.
