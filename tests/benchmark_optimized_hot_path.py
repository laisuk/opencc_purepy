"""Compare the integrated converter with the recorded pre-refactor commit.

Run from the root: python tests/benchmark_optimized_hot_path.py
Requires the sample files and Git history. Both paths load the same dictionaries.
"""
import hashlib
import json
import linecache
import pickle
import random
import statistics
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from opencc_purepy.core import OpenCC, convert_union_ranges_indexed

BASELINE_REF = '5a6f35d34c25b2f126912deeb11496be598037e4'
# Register in spawned children too, so baseline workers can be unpickled.
baseline = types.ModuleType('opencc_purepy._profiling_baseline_core')
baseline.__package__ = 'opencc_purepy'
sys.modules[baseline.__name__] = baseline
source = subprocess.check_output(
    ['git', 'show', BASELINE_REF + ':opencc_purepy/core.py'], cwd=str(ROOT)
).decode('utf-8')
linecache.cache['<pre-refactor core>'] = (len(source), None, source.splitlines(True),
                                       '<pre-refactor core>')
exec(compile(source, '<pre-refactor core>', 'exec'), baseline.__dict__)


def main():
    small = (ROOT / 'tests/sample_hans.txt').read_text(encoding='utf-8')
    large = (ROOT / 'tests/ChangFeng_Simp.txt').read_text(encoding='utf-8')
    old = baseline.OpenCC('s2t')
    new = OpenCC('s2t')
    old_union = old._get_dict_refs('s2t').round_1
    new_union = new._get_dict_refs('s2t').round_1
    # Baseline core uses the current dictionary loader. Remove acceleration data
    # it never reads, restoring the original worker payload for warm comparison.
    old_union._starter_lengths = None
    rng = random.Random(1234)
    report = {'python': sys.version, 'baseline_commit': BASELINE_REF,
              'pickle_payload_bytes': {'baseline': len(pickle.dumps(old_union)),
                                       'optimized': len(pickle.dumps(new_union))},
              'measurements': []}
    cases = [('sample_s2t', small, 15, 20),
             ('100k_s2t', large[:100000], 7, 1),
             ('full_serial', large, 5, 1),
             ('full_s2t_parallel', large, 5, 1),
             ('double_s2t_parallel', large * 2, 5, 1)]
    for name, text, trials, repetitions in cases:
        if name == 'full_serial':
            modes = {
                'baseline': lambda: ''.join(
                    baseline.OpenCC.convert_union_indexed(text[s:e], old_union)
                    for s, e in old.get_split_ranges(text, True)),
                'optimized': lambda: convert_union_ranges_indexed(
                    text, new.get_split_ranges(text, True), new_union),
            }
        else:
            modes = {'baseline': lambda: old.s2t(text),
                     'optimized': lambda: new.s2t(text)}
        expected = modes['baseline']()
        assert modes['optimized']() == expected
        timings = {mode: [] for mode in modes}
        for trial in range(trials):
            order = list(modes)
            rng.shuffle(order)
            for mode in order:
                start = time.perf_counter()
                for _ in range(repetitions):
                    output = modes[mode]()
                timings[mode].append((time.perf_counter() - start) * 1000 / repetitions)
                assert output == expected, (name, mode)
            print('{} trial {}/{}'.format(name, trial + 1, trials), flush=True)
        row = {'case': name, 'characters': len(text),
               'output_sha256': hashlib.sha256(expected.encode('utf-8')).hexdigest(),
               'timings_ms': {mode: {'median': statistics.median(values),
                                     'min': min(values), 'max': max(values)}
                              for mode, values in timings.items()}}
        row['time_reduction_percent'] = 100 * (
            1 - row['timings_ms']['optimized']['median'] / row['timings_ms']['baseline']['median'])
        report['measurements'].append(row)
        print(json.dumps(row, indent=2), flush=True)
    target = ROOT / ('tests/benchmark_optimized_hot_path_py{}.json'.format(
        ''.join(map(str, sys.version_info[:2]))))
    target.write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
