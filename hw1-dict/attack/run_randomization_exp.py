import gc
import json
import os
import random
import statistics
import sys
import time

ATTACK_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.abspath(os.path.join(ATTACK_DIR, "..", "src"))

for p in (ATTACK_DIR, SRC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from generate_collisions import build_collision_keys
from hash_table import HashTable


def measure_insert_ms(mode: str, keys: list[str], exp_seed: int, limit_sec: float = 5.0) -> float | None:
    rng = random.Random(exp_seed)
    gc.disable()
    t0 = time.perf_counter()
    ht = HashTable(mode=mode, rng=rng)
    for idx, k in enumerate(keys):
        ht.insert(k, idx)
        if idx % 500 == 0 and (time.perf_counter() - t0) > limit_sec:
            gc.enable()
            return None
    dt_ms = (time.perf_counter() - t0) * 1000.0
    gc.enable()
    return dt_ms


def main() -> None:
    sizes = [500, 1000, 2000, 4000, 8000]
    base_seed = 78698
    modes = ["fixed", "random_seed", "random_base"]

    out_dir = os.path.abspath(os.path.join(ATTACK_DIR, "..", "bench"))
    os.makedirs(out_dir, exist_ok=True)

    raw_records = []
    print(f"{'n':>6} | {'fixed (ms)':>12} | {'random_seed (ms)':>16} | {'random_base (ms)':>16}")
    print("-" * 60)

    for n in sizes:
        keys = build_collision_keys(n, base_seed)
        row_vals = {}

        for m_idx, mode in enumerate(modes):
            # Прогрев
            measure_insert_ms(mode, keys, base_seed + m_idx)
            samples = []
            timed_out = False
            for rep in range(5):
                val = measure_insert_ms(mode, keys, base_seed + 100 * (m_idx + 1) + rep)
                if val is None:
                    timed_out = True
                    break
                samples.append(val)

            if timed_out:
                row_vals[mode] = "TIMEOUT"
                raw_records.append({"n": n, "mode": mode, "median_ms": None, "timeout": True})
            else:
                med = statistics.median(samples)
                row_vals[mode] = f"{med:10.2f}"
                raw_records.append({"n": n, "mode": mode, "median_ms": med, "timeout": False})

        print(
            f"{n:6d} | {row_vals['fixed']:>12} | "
            f"{row_vals['random_seed']:>16} | {row_vals['random_base']:>16}"
        )

    json_path = os.path.join(out_dir, "randomization_results.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(raw_records, f, indent=2)
    print(f"\nРезультаты сохранены в {json_path}")


if __name__ == "__main__":
    main()