import time
import random
import statistics
import json
import gc
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from hash_table import HashTable
from bst import BST
from rb_tree import RBTree

class TimeoutException(Exception):
    pass

def generate_keys(n, seed):
    random.seed(seed)
    return [f"key_{random.getrandbits(64):x}" for _ in range(n)]

def gen_collisions(n, seed):
    random.seed(seed)
    A = "ba"
    B = b'a\x80'.decode('latin1')
    keys = set()
    while len(keys) < n:
        i = random.getrandbits(32)
        s = ""
        for _ in range(20):
            s += A if (i & 1) else B
            i >>= 1
        keys.add(s)
    return list(keys)

def measure(container_class, keys, limit_sec=10.0):
    gc.disable()
    t0 = time.perf_counter()
    c = container_class()

    try:
        #Вставка с проверкой времени каждые 1000 итераций
        for i, k in enumerate(keys):
            c.insert(k, 1)
            if i % 1000 == 0 and (time.perf_counter() - t0) > limit_sec:
                raise TimeoutException()
        t_insert = time.perf_counter() - t0

        #Поиск с проверкой времени
        t0 = time.perf_counter()
        for i, k in enumerate(keys):
            c.find(k)
            if i % 1000 == 0 and (time.perf_counter() - t0) > limit_sec:
                raise TimeoutException()
        t_find = time.perf_counter() - t0

    except TimeoutException:
        gc.enable()
        return None, None

    gc.enable()
    return t_insert * 1000, t_find * 1000

def main():
    sizes = [1000, 3000, 10000, 30000, 100000]
    seed = 78698
    results = []

    os.makedirs("bench", exist_ok=True)

    for n in sizes:
        print(f"\n--- Size: {n} ---")
        rand_keys = generate_keys(n, seed)
        sort_keys = sorted(rand_keys)
        coll_keys = gen_collisions(n, seed)

        loads = [("random", rand_keys), ("sorted", sort_keys), ("collisions", coll_keys)]
        impls = [("hash", HashTable), ("bst", BST), ("tree", RBTree)]

        for load_name, keys in loads:
            for impl_name, cls in impls:

                # Прогрев (1 раз)
                measure(cls, keys, limit_sec=10.0)

                times_insert = []
                times_find = []
                timeout_occurred = False

                # 7 повторов по протоколу С2
                for _ in range(7):
                    ti, tf = measure(cls, keys, limit_sec=10.0)
                    if ti is None:
                        timeout_occurred = True
                        break
                    times_insert.append(ti)
                    times_find.append(tf)

                if timeout_occurred:
                    print(f"  {load_name:10} | {impl_name:5} | TIMEOUT")
                    results.append({
                        "n": n, "load": load_name, "impl": impl_name,
                        "insert_med": None, "find_med": None, "timeout": True
                    })
                else:
                    med_ins = statistics.median(times_insert)
                    med_fnd = statistics.median(times_find)

                    # Считаем квартили для разброса
                    q1_ins, _, q3_ins = statistics.quantiles(times_insert, n=4)
                    q1_fnd, _, q3_fnd = statistics.quantiles(times_find, n=4)

                    results.append({
                        "n": n, "load": load_name, "impl": impl_name,
                        "insert_med": med_ins, "insert_q1": q1_ins, "insert_q3": q3_ins,
                        "find_med": med_fnd, "find_q1": q1_fnd, "find_q3": q3_fnd,
                        "timeout": False
                    })
                    print(f"  {load_name:10} | {impl_name:5} | Ins: {med_ins:8.2f} ms | Find: {med_fnd:8.2f} ms")

    with open("bench/results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nРезультаты сохранены в bench/results.json")

if __name__ == "__main__":
    main()