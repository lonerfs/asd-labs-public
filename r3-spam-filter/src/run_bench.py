from __future__ import annotations

import argparse
import random
import statistics
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from classifier import create_r3_vocab, extract_word_set, majority_label, sym_diff_distance
from main import VARIANT_SEED, is_valid_label, parse_k_header, select_neighbors, strip_line_ends_and_ws

try:
    import gen_2 as gen_mod
except ImportError:
    gen_mod = None


def generate_synthetic_lines(n: int, seed: int, queries: int, k: int) -> list[bytes]:
    if gen_mod is not None and hasattr(gen_mod, "doc") and hasattr(gen_mod, "CLASSES") and hasattr(gen_mod, "COMMON"):
        rng = random.Random(seed)
        noise = max(100, n * 2)
        labels = ["ham"] * 5 + ["spam"] * 3 + ["phish"] * 2
        lines = [f"K {k}", "TRAIN"]
        for _ in range(n):
            lbl = rng.choice(labels)
            lines.append(f"{lbl} || {gen_mod.doc(rng, gen_mod.CLASSES[lbl], rng.randint(6, 20), noise)}")
        lines.append("QUERY")
        for _ in range(queries):
            lbl = rng.choice(labels)
            lines.append(gen_mod.doc(rng, gen_mod.CLASSES[lbl], rng.randint(6, 20), noise))
        return [line.encode("utf-8") for line in lines]

    rng = random.Random(seed)
    ham_w = ["отчёт", "встреча", "проект", "сервер", "задачи", "календарь", "документы", "тестирование"]
    spam_w = ["скидка", "кредит", "акция", "бонус", "выиграли", "бесплатно", "предложение", "таблетка"]
    phish_w = ["пароль", "логин", "верификация", "блокировка", "реквизиты", "облако", "ссылка", "аккаунт"]
    pools = {"ham": ham_w, "spam": spam_w, "phish": phish_w}
    noise = max(100, n * 2)

    lines = [f"K {k}", "TRAIN"]
    for _ in range(n):
        lbl = rng.choice(["ham", "spam", "phish"])
        words = [rng.choice(pools[lbl]) if rng.random() < 0.7 else f"w{rng.randrange(noise)}" for _ in range(12)]
        lines.append(f"{lbl} || {' '.join(words)}")
    lines.append("QUERY")
    for _ in range(queries):
        lbl = rng.choice(["ham", "spam", "phish"])
        words = [rng.choice(pools[lbl]) if rng.random() < 0.7 else f"w{rng.randrange(noise)}" for _ in range(12)]
        lines.append(" ".join(words))
    return [line.encode("utf-8") for line in lines]


def parse_input_lines(raw_lines: list[bytes]) -> tuple[int, list[tuple[int, str, bytes]], list[bytes]]:
    non_empty: list[tuple[int, bytes, bytes]] = []
    for idx_zero, raw in enumerate(raw_lines):
        line_no = idx_zero + 1
        trimmed = strip_line_ends_and_ws(raw)
        if trimmed:
            non_empty.append((line_no, raw, trimmed))

    if len(non_empty) < 2:
        raise ValueError(f"bad_header at line {len(non_empty) + 1}")

    k_val = parse_k_header(non_empty[0][2])
    if k_val is None:
        raise ValueError(f"bad_header at line {non_empty[0][0]}")

    if non_empty[1][2] != b"TRAIN":
        raise ValueError(f"bad_header at line {non_empty[1][0]}")

    train_raw: list[tuple[int, str, bytes]] = []
    query_raw: list[bytes] = []
    mode = "TRAIN"

    for line_no, raw_line, trimmed in non_empty[2:]:
        if mode == "TRAIN":
            if trimmed == b"QUERY":
                mode = "QUERY"
                continue
            sep_pos = raw_line.find(b"||")
            if sep_pos == -1:
                continue
            raw_label = raw_line[:sep_pos]
            if not is_valid_label(raw_label):
                continue
            label = raw_label.strip(b" \t").decode("utf-8", errors="replace")
            train_raw.append((line_no, label, raw_line[sep_pos + 2 :]))
        else:
            query_raw.append(raw_line)

    return k_val, train_raw, query_raw


def benchmark_single_run(
        k_val: int,
        train_raw: list[tuple[int, str, bytes]],
        query_raw: list[bytes],
        method: str,
        seed: int = VARIANT_SEED,
) -> dict[str, float | int]:
    t0 = time.perf_counter_ns()
    vocab = create_r3_vocab(seed=seed, load_factor=0.5)
    train_items: list[tuple[int, str, list[int]]] = [
        (line_no, label, extract_word_set(raw_text, vocab))
        for line_no, label, raw_text in train_raw
    ]
    query_sets: list[list[int]] = [extract_word_set(q_text, vocab) for q_text in query_raw]
    t1 = time.perf_counter_ns()

    dist_ns = 0
    select_ns = 0

    for q_set in query_sets:
        if not train_items:
            continue

        td0 = time.perf_counter_ns()
        candidates = [(sym_diff_distance(q_set, t_set), line_no, label) for line_no, label, t_set in train_items]
        td1 = time.perf_counter_ns()
        dist_ns += td1 - td0

        ts0 = time.perf_counter_ns()
        top_k = select_neighbors(candidates, k_val, method=method, seed=seed)
        ts1 = time.perf_counter_ns()
        select_ns += ts1 - ts0

        _ = majority_label(top_k)

    return {
        "vocab_ms": (t1 - t0) / 1e6,
        "dist_ms": dist_ns / 1e6,
        "select_ms": select_ns / 1e6,
        "vocab_len": len(vocab),
        "vocab_cap": vocab.capacity,
        "load_factor": vocab.load_factor,
        "avg_probes": vocab.avg_probes,
        "max_probes": vocab.max_probes,
        "resizes": vocab.resizes,
    }


def summarize_ms(values: list[float]) -> str:
    med = statistics.median(values)
    if len(values) >= 4:
        q1, _, q3 = statistics.quantiles(values, n=4)
        spread = f"IQR={q3 - q1:.4f}"
    else:
        spread = f"span={max(values) - min(values):.4f}"
    return f"med={med:.4f}ms ({spread}; min={min(values):.4f}, max={max(values):.4f})"


def run_series(
        sizes: list[int],
        repeats: int,
        seed: int,
        queries: int,
        k_fixed: int,
        k_ratio: float | None,
        methods: list[str],
        input_file: str | None = None,
) -> None:
    if input_file is not None:
        raw_lines = Path(input_file).read_bytes().split(b"\n")
        base_k, train_raw, query_raw = parse_input_lines(raw_lines)
        for method in methods:
            vocab_runs: list[float] = []
            dist_runs: list[float] = []
            select_runs: list[float] = []
            last_stats: dict[str, float | int] = {}
            for _ in range(repeats):
                res = benchmark_single_run(base_k, train_raw, query_raw, method=method, seed=seed)
                vocab_runs.append(float(res["vocab_ms"]))
                dist_runs.append(float(res["dist_ms"]))
                select_runs.append(float(res["select_ms"]))
                last_stats = res
            print(
                f"FILE={Path(input_file).name} method={method} k={base_k} | "
                f"select: {summarize_ms(select_runs)} | "
                f"vocab: {summarize_ms(vocab_runs)} | dist: {summarize_ms(dist_runs)} | "
                f"HT(n={last_stats['vocab_len']}, cap={last_stats['vocab_cap']}, "
                f"lf={float(last_stats['load_factor']):.3f}, avg_p={float(last_stats['avg_probes']):.2f}, "
                f"max_p={last_stats['max_probes']}, resizes={last_stats['resizes']})"
            )
        return

    for n in sizes:
        k_val = max(1, int(n * k_ratio)) if k_ratio is not None else k_fixed
        raw_lines = generate_synthetic_lines(n=n, seed=seed, queries=queries, k=k_val)
        parsed_k, train_raw, query_raw = parse_input_lines(raw_lines)

        for method in methods:
            vocab_runs = []
            dist_runs = []
            select_runs = []
            last_stats = {}
            for _ in range(repeats):
                res = benchmark_single_run(parsed_k, train_raw, query_raw, method=method, seed=seed)
                vocab_runs.append(float(res["vocab_ms"]))
                dist_runs.append(float(res["dist_ms"]))
                select_runs.append(float(res["select_ms"]))
                last_stats = res

            print(
                f"N={n} K={parsed_k} method={method} | "
                f"select: {summarize_ms(select_runs)} | "
                f"vocab: {summarize_ms(vocab_runs)} | dist: {summarize_ms(dist_runs)} | "
                f"HT(n={last_stats['vocab_len']}, cap={last_stats['vocab_cap']}, "
                f"lf={float(last_stats['load_factor']):.3f}, avg_p={float(last_stats['avg_probes']):.2f}, "
                f"max_p={last_stats['max_probes']}, resizes={last_stats['resizes']})"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark runner for R3 spam filter")
    parser.add_argument("--input", type=str, default=None, help="Optional input file (e.g. personal.in)")
    parser.add_argument("--sizes", type=int, nargs="+", default=[1000, 2000, 4000, 8000, 16000, 32000])
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--seed", type=int, default=VARIANT_SEED)
    parser.add_argument("--queries", type=int, default=20)
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--k-ratio", type=float, default=None, help="If set, k = max(1, int(N * k_ratio))")
    parser.add_argument("--methods", type=str, nargs="+", choices=["sort", "heap", "select"], default=["sort", "heap", "select"])
    args = parser.parse_args()

    run_series(
        sizes=args.sizes,
        repeats=args.repeats,
        seed=args.seed,
        queries=args.queries,
        k_fixed=args.k,
        k_ratio=args.k_ratio,
        methods=args.methods,
        input_file=args.input,
    )


if __name__ == "__main__":
    main()