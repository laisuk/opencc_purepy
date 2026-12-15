"""Compare serial whole/split conversion and the stock automatic path.

Run: .venv/Scripts/python.exe tests/profile_large_hot_path.py
Conversion candidates live only in this profiling process.
"""
import cProfile
import hashlib
import io
import json
import pstats
import random
import statistics
import sys
import time
from pathlib import Path
from types import SimpleNamespace

from profile_hot_path import candidate, lengths_candidate
from benchmark_optimized_hot_path import baseline
from opencc_purepy.core import OpenCC, convert_union_ranges_indexed
from opencc_purepy.starter_union import StarterUnion

ROOT = Path(__file__).resolve().parents[1]


def stats(values):
    return {'median_ms': statistics.median(values),
            'min_ms': min(values), 'max_ms': max(values)}


def elapsed(fn):
    start = time.perf_counter()
    result = fn()
    return (time.perf_counter() - start) * 1000, result


def profile(fn):
    profiler = cProfile.Profile()
    profiler.runcall(fn)
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats('tottime').print_stats(15)
    return stream.getvalue()


def bounded_lengths(text, union, lengths, regex):
    """Honor inclusive delimiter boundaries without per-segment calls/slices."""
    view = SimpleNamespace(merged_map=union.merged_map, cap=union.cap,
                           _starter_lengths=lengths)
    return convert_union_ranges_indexed(text, inclusive_ranges(text, regex), view)


def inclusive_ranges(text, regex):
    start = 0
    for match in regex.finditer(text):
        end = match.end()
        yield start, end
        start = end
    if start < len(text):
        yield start, len(text)


def build_lengths(union):
    lengths = {}
    for key in union.merged_map:
        if key:
            lengths.setdefault(key[0], set()).add(len(key))
    return {starter: tuple(sorted(values, reverse=True))
            for starter, values in lengths.items()}


def main():
    text = (ROOT / 'tests/ChangFeng_Simp.txt').read_text(encoding='utf-8')
    cc = baseline.OpenCC('s2t')
    union = cc._get_dict_refs('s2t').round_1
    original = baseline.OpenCC.convert_union_indexed
    faster = lengths_candidate(original)
    inline = candidate(True)
    index_ms, lengths = elapsed(lambda: build_lengths(union))
    # Warm both conversion indexes outside measurement.
    original('汉字', union)
    faster('汉字', union)
    rng = random.Random(1234)
    result = {'python': sys.version, 'characters': len(text),
              'utf8_bytes_after_read': len(text.encode('utf-8')),
              'input_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
              'length_index_build_ms': index_ms,
              'measurements': []}
    print('Input characters: {}'.format(len(text)), flush=True)
    for size in (9999, 10000, 100000, len(text)):
        value = text[:size]
        split_time, ranges = elapsed(lambda: cc.get_split_ranges(value, inclusive=True))
        expected = ''.join(original(value[s:e], union) for s, e in ranges)
        modes = {
            'baseline_whole': lambda: original(value, union),
            'baseline_split': lambda: ''.join(original(value[s:e], union) for s, e in cc.get_split_ranges(value, True)),
            'baseline_precomputed_ranges': lambda: ''.join(original(value[s:e], union) for s, e in ranges),
            'inline_min_split': lambda: ''.join(inline(value[s:e], union) for s, e in cc.get_split_ranges(value, True)),
            'cached_lengths_whole': lambda: faster(value, union),
            'cached_lengths_split': lambda: ''.join(faster(value[s:e], union) for s, e in cc.get_split_ranges(value, True)),
            'cached_lengths_bounded_loop': lambda: bounded_lengths(value, union, lengths, cc.delimiter_regex),
        }
        equal = {}
        samples = {name: [] for name in modes}
        # Each timed output is checked after the timer stops.
        for trial in range(5):
            order = list(modes)
            rng.shuffle(order)
            for name in order:
                duration, output = elapsed(modes[name])
                samples[name].append(duration)
                equal[name] = output == expected
                if name != 'baseline_whole' and name != 'cached_lengths_whole':
                    assert equal[name], (size, name)
            print('Finished {} chars, trial {}/5'.format(size, trial + 1), flush=True)
        automatic = []
        for _ in range(3):
            duration, output = elapsed(lambda: cc.s2t(value))
            automatic.append(duration)
            # Below threshold the stock path is whole-text, otherwise segmented.
            if size >= 10000:
                assert output == expected
            else:
                assert output == original(value, union)
        row = {'characters': size, 'ranges': len(ranges),
               'average_segment_length': size / len(ranges),
               'max_segment_length': max(e - s for s, e in ranges),
               'parallel_threshold_met': len(ranges) > 1000 and size >= 1000000,
               'split_once_ms': split_time,
               'timings': {name: stats(values) for name, values in samples.items()},
               'stock_automatic': stats(automatic),
               'same_output_as_segmented_baseline': equal,
               'segmented_output_sha256': hashlib.sha256(expected.encode('utf-8')).hexdigest()}
        result['measurements'].append(row)
        print(json.dumps(row, indent=2), flush=True)
    # A custom phrase demonstrates why removing segmentation is a semantic change.
    custom = StarterUnion({'汉，字': 'CROSS', '汉': 'H', '字': 'Z'}, 3)
    custom.build_starter_index()
    witness = '汉，字'
    result['delimiter_crossing_example'] = {
        'input': witness,
        'whole': original(witness, custom),
        'split': ''.join(original(witness[s:e], custom) for s, e in cc.get_split_ranges(witness, True))}
    assert bounded_lengths(witness, custom, build_lengths(custom), cc.delimiter_regex) == result['delimiter_crossing_example']['split']
    # Check the fused path against all cached union rounds, including punctuation.
    validation = 0
    for config in OpenCC.CONFIG_LIST:
        for punct in (False, True):
            refs = cc._get_dict_refs(config + ('_punct' if punct else ''))
            for slot in (refs.round_1, refs.round_2, refs.round_3):
                if slot is None:
                    continue
                index = build_lengths(slot)
                for edge in ('', '汉，字\n𠀀😀', text[:10000]):
                    target = ''.join(original(edge[s:e], slot) for s, e in cc.get_split_ranges(edge, True))
                    assert bounded_lengths(edge, slot, index, cc.delimiter_regex) == target
                    validation += 1
    result['bounded_loop_additional_equivalence_checks'] = validation
    # Profile serial paths so child-process execution is not omitted.
    profiles = '\nBASELINE SERIAL SPLIT\n' + profile(modes['baseline_split'])
    profiles += '\nCACHED LENGTHS SERIAL SPLIT\n' + profile(modes['cached_lengths_split'])
    profiles += '\nCACHED LENGTHS BOUNDED LOOP\n' + profile(modes['cached_lengths_bounded_loop'])
    report = json.dumps(result, indent=2, ensure_ascii=False) + '\n' + profiles
    (ROOT / 'tests/profile_large_hot_path_results.txt').write_text(report, encoding='utf-8')
    print(profiles, flush=True)


if __name__ == '__main__':
    main()
