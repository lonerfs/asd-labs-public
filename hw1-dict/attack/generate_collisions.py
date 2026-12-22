import random
import sys


def build_collision_keys(n: int, seed: int) -> list[str]:
    #Базовые ASCII-блоки одинаковой UTF-8 длины (2 байта) с равным хешем по основанию 31 (mod 2^32):
    #h("b!") = 98 * 31 + 33 = 3071
    #h("a@") = 97 * 31 + 64 = 3071
    A = "b!"
    B = "a@"

    blocks = 20
    max_unique = 1 << blocks
    if n > max_unique:
        raise ValueError(f"Запрошено n={n}, максимум уникальных ключей из {blocks} блоков: {max_unique}")

    rng = random.Random(seed)
    keys: set[str] = set()
    while len(keys) < n:
        i = rng.getrandbits(blocks)
        chars = []
        for _ in range(blocks):
            chars.append(A if (i & 1) else B)
            i >>= 1
        keys.add("".join(chars))

    return list(keys)


def solve() -> None:
    if len(sys.argv) < 3:
        print("Usage: generate_collisions.py <N> <seed>")
        sys.exit(1)

    n = int(sys.argv[1])
    seed = int(sys.argv[2])

    keys = build_collision_keys(n, seed)
    for k in keys:
        print(k)
    print(n)


if __name__ == "__main__":
    solve()