"""Reproducible s2t profiling and isolated hot-loop experiments.

Run from the repository root: python tests/profile_hot_path.py
Production code is never modified; candidate functions are patched in memory.
"""
import cProfile
import hashlib
import inspect
import io
import json
import platform
import pstats
import random
import statistics
import sys
import textwrap
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from opencc_purepy.core import OpenCC, convert_union_ranges_indexed
from opencc_purepy.starter_union import StarterUnion
from benchmark_optimized_hot_path import baseline

# Keep the historical experiments anchored to the pre-refactor converter.
OpenCC = baseline.OpenCC


def candidate(inline_min=False, single=False):
    source = textwrap.dedent(inspect.getsource(baseline.OpenCC.convert_union_indexed))
    source = source.replace('@staticmethod\n', '')
    if inline_min:
        source = source.replace('min(cap_here, remaining)',
                                '(cap_here if cap_here < remaining else remaining)')
        source = source.replace('min(cap_eff, global_cap)',
                                '(cap_eff if cap_eff < global_cap else global_cap)')
    if single:
        source = source.replace('            replacement = get(segment[i:i + length])',
                                '            replacement = get(starter if length == 1 else segment[i:i + length])')
    namespace = dict(baseline.OpenCC.convert_union_indexed.__globals__)
    exec(source, namespace)
    return namespace['convert_union_indexed']


def lengths_candidate(original):
    cache = {}

    def convert(segment, union):
        entry = cache.get(id(union))
        if entry is None:
            lengths = {}
            for key in union.merged_map:
                if key:
                    lengths.setdefault(key[0], set()).add(len(key))
            lengths = {starter: tuple(sorted(values, reverse=True))
                       for starter, values in lengths.items()}
            view = SimpleNamespace(merged_map=union.merged_map, cap=union.cap,
                                   _starter_lengths=lengths)
            cache[id(union)] = (union, view)
        else:
            view = entry[1]
        view.cap = union.cap
        return convert_union_ranges_indexed(segment, ((0, len(segment)),), view)

    return convert


def main():
    text = (ROOT / 'tests/sample_hans.txt').read_text(encoding='utf-8')
    start = time.perf_counter()
    cc = OpenCC('s2t')
    init = time.perf_counter() - start
    start = time.perf_counter()
    expected = cc.s2t(text)
    first = time.perf_counter() - start
    original = baseline.OpenCC.convert_union_indexed
    functions = {'baseline': original, 'inline_min': candidate(True),
                 'single_char_lookup': candidate(single=True),
                 'combined': candidate(True, True),
                 'cached_lengths': lengths_candidate(original)}
    # Compare every config, punctuation setting, sample, and small edge inputs.
    cases = [text, (ROOT / 'tests/sample_hant.txt').read_text(encoding='utf-8'),
             '', 'abc 123\n，。', '头发发展干杯后台著作', '𠀀😀汉字', text[:9999]]
    validation = 0
    for config in OpenCC.CONFIG_LIST:
        converter = OpenCC(config)
        for punct in (False, True):
            for value in cases:
                OpenCC.convert_union_indexed = staticmethod(original)
                target = converter.convert(value, punct)
                for name, fn in functions.items():
                    OpenCC.convert_union_indexed = staticmethod(fn)
                    assert converter.convert(value, punct) == target, (name, config)
                    validation += 1
    # Synthetic dictionaries cover empty replacements, astral starters, long keys,
    # an explicitly lower global cap, and random greedy matching collisions.
    rng = random.Random(1234)
    for _ in range(100):
        mapping = {''.join(rng.choice('ab汉𠀀') for _ in range(rng.randrange(1, 9))):
                   rng.choice(['', 'X', '汉字']) for _ in range(50)}
        mapping['a' * 70] = 'LONG'
        union = StarterUnion(mapping, rng.choice([0, 3, 70]))
        union.build_starter_index()
        value = 'a' * 75 + ''.join(rng.choice('ab汉𠀀!') for _ in range(150))
        target = original(value, union)
        for fn in functions.values():
            assert fn(value, union) == target
            validation += 1
    OpenCC.convert_union_indexed = staticmethod(original)
    profiler = cProfile.Profile()
    profiler.enable()
    for _ in range(100):
        cc.s2t(text)
    profiler.disable()
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats('tottime').print_stats(20)
    samples = {name: [] for name in functions}
    # Interleave candidates to reduce drift; use unprofiled wall-clock timings.
    for _ in range(15):
        order = list(functions)
        rng.shuffle(order)
        for name in order:
            OpenCC.convert_union_indexed = staticmethod(functions[name])
            assert cc.s2t(text) == expected
            start = time.perf_counter()
            for _ in range(30):
                cc.s2t(text)
            samples[name].append((time.perf_counter() - start) * 1000 / 30)
    OpenCC.convert_union_indexed = staticmethod(original)
    result = {'python': sys.version, 'platform': platform.platform(),
              'characters': len(text), 'utf8_bytes': len(text.encode('utf-8')),
              'input_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
              'output_sha256': hashlib.sha256(expected.encode('utf-8')).hexdigest(),
              'initialization_ms': init * 1000, 'first_s2t_ms': first * 1000,
              'equivalence_checks': validation,
              'timings_ms': {name: {'median': statistics.median(values),
                                   'min': min(values), 'max': max(values)}
                             for name, values in samples.items()}}
    report = json.dumps(result, indent=2) + '\n\n' + stream.getvalue()
    (ROOT / 'tests/profile_hot_path_results.txt').write_text(report, encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
