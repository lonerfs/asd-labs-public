from __future__ import annotations

import argparse
import os
import sys
import time

from classifier import create_r3_vocab, extract_word_set, majority_label, sym_diff_distance
from heap import MaxHeapK
from quickselect import select_top_k

VARIANT_SEED = 78698


def strip_line_ends_and_ws(raw_line: bytes) -> bytes:
    if raw_line.endswith(b"\n"):
        raw_line = raw_line[:-1]
    return raw_line.strip(b"\r \t")


def parse_k_header(trimmed: bytes) -> int | None:
    if not trimmed.startswith(b"K"):
        return None
    rest = trimmed[1:]
    if not rest or not rest[:1].isspace():
        return None
    digits = rest.strip(b" \t")
    if not digits or not all(0x30 <= c <= 0x39 for c in digits):
        return None
    k_val = int(digits.decode("ascii"))
    if k_val < 1 or k_val > 10**9:
        return None
    return k_val


def is_valid_label(raw_label: bytes) -> bool:
    lbl = raw_label.strip(b" \t")
    if not lbl:
        return False
    for c in lbl:
        if c in (0x20, 0x09, 0x0A, 0x0D):
            return False
    return True


def select_neighbors(
        candidates: list[tuple[int, int, str]],
        k: int,
        method: str,
        seed: int = VARIANT_SEED,
) -> list[tuple[int, int, str]]:
    if not candidates:
        return []
    limit = k if k < len(candidates) else len(candidates)
    if method == "sort":
        return sorted(candidates)[:limit]
    if method == "heap":
        hp = MaxHeapK(limit)
        for cand in candidates:
            hp.push(cand)
        return hp.sorted_result()
    if method == "select":
        return select_top_k(candidates, limit, seed=seed)
    raise ValueError(f"Unknown method: {method}")


def run_pipeline(
        input_path: str,
        output_path: str,
        method: str,
        bench_select: bool = False,
) -> None:
    with open(input_path, "rb") as f:
        raw_lines = f.read().split(b"\n")

    non_empty: list[tuple[int, bytes, bytes]] = []
    for idx_zero, raw in enumerate(raw_lines):
        line_no = idx_zero + 1
        trimmed = strip_line_ends_and_ws(raw)
        if trimmed:
            non_empty.append((line_no, raw, trimmed))

    if len(non_empty) < 2:
        err_line = len(non_empty) + 1
        with open(output_path, "w", encoding="utf-8", newline="\n") as out:
            out.write(f"ERROR {err_line} bad_header\n")
        return

    k_line_no, _, k_trimmed = non_empty[0]
    k_val = parse_k_header(k_trimmed)
    if k_val is None:
        with open(output_path, "w", encoding="utf-8", newline="\n") as out:
            out.write(f"ERROR {k_line_no} bad_header\n")
        return

    train_hdr_line_no, _, train_hdr_trimmed = non_empty[1]
    if train_hdr_trimmed != b"TRAIN":
        with open(output_path, "w", encoding="utf-8", newline="\n") as out:
            out.write(f"ERROR {train_hdr_line_no} bad_header\n")
        return

    errors: list[str] = []
    train_items: list[tuple[int, str, list[int]]] = []
    queries: list[list[int]] = []
    vocab = create_r3_vocab(seed=VARIANT_SEED, load_factor=0.5)

    mode = "TRAIN"
    for line_no, raw_line, trimmed in non_empty[2:]:
        if mode == "TRAIN":
            if trimmed == b"QUERY":
                mode = "QUERY"
                continue
            sep_pos = raw_line.find(b"||")
            if sep_pos == -1:
                errors.append(f"ERROR {line_no} bad_train_line")
                continue
            raw_label = raw_line[:sep_pos]
            if not is_valid_label(raw_label):
                errors.append(f"ERROR {line_no} bad_train_line")
                continue
            label = raw_label.strip(b" \t").decode("utf-8", errors="replace")
            raw_text = raw_line[sep_pos + 2 :]
            wset = extract_word_set(raw_text, vocab)
            train_items.append((line_no, label, wset))
        else:
            queries.append(extract_word_set(raw_line, vocab))

    out_lines: list[str] = list(errors)
    total_select_ns = 0

    for q_idx, q_set in enumerate(queries, start=1):
        if not train_items:
            out_lines.append(f"Q {q_idx} -")
            continue

        candidates: list[tuple[int, int, str]] = []
        for line_no, label, t_set in train_items:
            dist = sym_diff_distance(q_set, t_set)
            candidates.append((dist, line_no, label))

        t0 = time.perf_counter_ns()
        top_k = select_neighbors(candidates, k_val, method=method, seed=VARIANT_SEED)
        t1 = time.perf_counter_ns()
        total_select_ns += t1 - t0

        pred_label = majority_label(top_k)
        neighbors_str = " ".join(f"{line_no}:{dist}" for dist, line_no, _ in top_k)
        out_lines.append(f"Q {q_idx} {pred_label} {neighbors_str}")

    with open(output_path, "w", encoding="utf-8", newline="\n") as out:
        if out_lines:
            out.write("\n".join(out_lines) + "\n")

    if bench_select:
        sys.stderr.write(f"SELECT_TIME_MS method={method} total_ms={total_select_ns / 1e6:.6f}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="R3 Spam Filter")
    parser.add_argument("--method", choices=["sort", "heap", "select"], required=True)
    parser.add_argument("input_file")
    parser.add_argument("output_file")
    parser.add_argument("--bench-select", action="store_true")
    args = parser.parse_args()

    bench_flag = args.bench_select or os.environ.get("R3_BENCH_SELECT") == "1"
    run_pipeline(args.input_file, args.output_file, args.method, bench_select=bench_flag)


if __name__ == "__main__":
    main()