import argparse
from io import BytesIO
import json
from pathlib import Path
import platform
import random
import subprocess
import sys
from time import perf_counter_ns
import tracemalloc

from main import read_input
from scanner import AhoCorasick, naive_search

SEED = 601580
SIZES = (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024)
DATA_SIZE = 30_000


def measure(action, use_result):
    def batch(repeats):
        total = checksum = 0
        for _ in range(repeats):
            start = perf_counter_ns()
            result = action()
            total += perf_counter_ns() - start
            checksum += use_result(result)
            del result
        return total, checksum

    repeats = 1
    while batch(repeats)[0] < 25_000_000:
        repeats *= 2
    for _ in range(3):
        batch(repeats)
    runs = [batch(repeats) for _ in range(7)]
    if min(ns for ns, _ in runs) < 10_000_000:
        repeats *= 2
        for _ in range(3):
            batch(repeats)
        runs = [batch(repeats) for _ in range(7)]
    return {
        "repeats": repeats,
        "samples_ms": [ns / repeats / 1e6 for ns, _ in runs],
        "batch_ms": [ns / 1e6 for ns, _ in runs],
        "checksum": [checksum for _, checksum in runs],
    }


def result_sum(answers):
    return sum(count for count, _ in answers)


def ordinary_input(k):
    gen = Path(__file__).with_name("gen.py")
    raw = subprocess.check_output(
        [sys.executable, gen, str(k), str(SEED), "--size", str(DATA_SIZE)]
    )
    return read_input(BytesIO(raw))


def worst_cases():
    # The same benign byte patterns are applied to ordinary and repetitive data.
    rng = random.Random(SEED)
    ordinary = bytes(rng.choice(b"abcd") for _ in range(DATA_SIZE))
    repeated = b"a" * DATA_SIZE
    long_pattern = [b"a" * 63 + b"b"]
    suffixes = [b"a" * size for size in range(1, 13)]
    normal_node = AhoCorasick(suffixes, len(ordinary))
    repeated_node = AhoCorasick(suffixes, len(repeated))
    return {
        "naive_normal": measure(lambda: naive_search(long_pattern, ordinary), result_sum),
        "naive_repeated": measure(lambda: naive_search(long_pattern, repeated), result_sum),
        "ac_normal": measure(lambda: normal_node.search(ordinary), result_sum),
        "ac_repeated": measure(lambda: repeated_node.search(repeated), result_sum),
        "ac_normal_matches": result_sum(normal_node.search(ordinary)),
        "ac_repeated_matches": result_sum(repeated_node.search(repeated)),
    }


def main():
    parser = argparse.ArgumentParser(description="Measure scanning separately from construction")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = []
    for k in SIZES:
        patterns, data = ordinary_input(k)
        assert len(patterns) == k and len(data) == DATA_SIZE
        automaton = AhoCorasick(patterns, len(data))
        baseline = naive_search(patterns, data)
        assert baseline == automaton.search(data)
        rows.append({
            "k": k, "length_sum": sum(map(len, patterns)), "nodes": len(automaton.nodes),
            "matches": result_sum(baseline),
            "naive": measure(lambda: naive_search(patterns, data), result_sum),
            "ac": measure(lambda: automaton.search(data), result_sum),
            "build": measure(lambda: AhoCorasick(patterns, len(data)), lambda tree: len(tree.nodes)),
        })
        print(f"K = {k}", flush=True)

    tracemalloc.start()
    memory_sample = AhoCorasick(patterns, len(data))
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert len(memory_sample.nodes) == rows[-1]["nodes"]
    result = {
        "python": platform.python_version(), "seed": SEED, "data_size": DATA_SIZE,
        "warmups": 3, "runs": 7, "rows": rows, "worst": worst_cases(),
        "memory_bytes": current, "peak_build_bytes": peak,
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
