import random
from interface import DictionaryInterface

MASK32 = 0xFFFFFFFF
MOD61 = (1 << 61) - 1


def default_hash(s: str) -> int:
    # Полиномиальный хеш по основанию 31 mod 2^32 (h0 = 0)
    h = 0
    for b in s.encode('utf-8'):
        h = (h * 31 + b) & MASK32
    return h


def make_random_seed_hash(seed: int):
    seed32 = seed & MASK32

    def _hash(s: str) -> int:
        # Случайное начальное значение h0 вместо 0, но основание 31 и mod 2^32 прежние
        h = seed32
        for b in s.encode('utf-8'):
            h = (h * 31 + b) & MASK32
        return h

    return _hash


def _mul_mod61(a: int, b: int) -> int:
    prod = a * b
    res = (prod & MOD61) + (prod >> 61)
    if res >= MOD61:
        res -= MOD61
    return res


def make_random_base_mod61_hash(base: int):
    base61 = base % MOD61
    if base61 < 2:
        base61 = 2

    def _hash(s: str) -> int:
        # Полином по случайному основанию base61 по модулю простого числа 2^61 - 1
        h = 0
        for b in s.encode('utf-8'):
            h = _mul_mod61(h, base61) + b
            if h >= MOD61:
                h -= MOD61
        return h

    return _hash


class HashTable(DictionaryInterface):
    def __init__(
            self,
            hash_func=None,
            mode: str = "fixed",
            seed: int | None = None,
            base: int | None = None,
            rng: random.Random | None = None,
    ):
        self.mode = mode
        self.seed = None
        self.base = None

        if hash_func is not None:
            self.hash_func = hash_func
        elif mode == "fixed":
            self.seed = 0
            self.base = 31
            self.hash_func = default_hash
        elif mode == "random_seed":
            r = rng if rng is not None else random.Random()
            self.seed = r.randrange(0, 1 << 32) if seed is None else (seed & MASK32)
            self.base = 31
            self.hash_func = make_random_seed_hash(self.seed)
        elif mode == "random_base":
            r = rng if rng is not None else random.Random()
            self.base = r.randrange(2, MOD61 - 1) if base is None else base
            self.hash_func = make_random_base_mod61_hash(self.base)
        else:
            raise ValueError(f"Unknown hash mode: {mode}")

        self.capacity = 8
        self.size_val = 0
        self.tombstones = 0
        self.TOMBSTONE = object()
        self.keys = [None] * self.capacity
        self.values = [None] * self.capacity

    def _h2(self, h: int) -> int:
        # h2 берется из того же h, делаем нечетным
        h2 = (h ^ (h >> 16)) | 1
        return h2

    def _probe(self, h: int, i: int) -> int:
        h2 = self._h2(h)
        return (h + i * h2) & (self.capacity - 1)

    def _resize(self):
        old_keys, old_values = self.keys, self.values
        self.capacity *= 2
        self.keys = [None] * self.capacity
        self.values = [None] * self.capacity
        self.size_val = 0
        self.tombstones = 0

        for k, v in zip(old_keys, old_values):
            if k is not None and k is not self.TOMBSTONE:
                self.insert(k, v)

    def insert(self, key: str, value: int) -> str:
        # Порог заполнения с учетом надгробий (50%)
        if (self.size_val + self.tombstones) * 2 >= self.capacity:
            self._resize()

        h = self.hash_func(key)
        i = 0
        first_tombstone = -1
        while True:
            idx = self._probe(h, i)
            if self.keys[idx] is None:
                if first_tombstone != -1:
                    idx = first_tombstone
                    self.tombstones -= 1
                self.keys[idx] = key
                self.values[idx] = value
                self.size_val += 1
                return 'NEW'
            elif self.keys[idx] is self.TOMBSTONE:
                if first_tombstone == -1:
                    first_tombstone = idx
            elif self.keys[idx] == key:
                self.values[idx] = value
                return 'UPDATED'
            i += 1

    def find(self, key: str):
        h = self.hash_func(key)
        i = 0
        while True:
            idx = self._probe(h, i)
            if self.keys[idx] is None:
                return None
            elif self.keys[idx] is self.TOMBSTONE:
                pass
            elif self.keys[idx] == key:
                return self.values[idx]
            i += 1

    def erase(self, key: str) -> bool:
        h = self.hash_func(key)
        i = 0
        while True:
            idx = self._probe(h, i)
            if self.keys[idx] is None:
                return False
            elif self.keys[idx] is self.TOMBSTONE:
                pass
            elif self.keys[idx] == key:
                self.keys[idx] = self.TOMBSTONE
                self.values[idx] = None
                self.size_val -= 1
                self.tombstones += 1
                return True
            i += 1

    def size(self) -> int:
        return self.size_val

    def dump(self, out_file):
        items = [
            (k, v)
            for k, v in zip(self.keys, self.values)
            if k is not None and k is not self.TOMBSTONE
        ]
        items.sort(key=lambda x: x[0].encode('utf-8'))

        out_file.write("DUMP\n")
        out_file.write(f"{len(items)}\n")
        for k, v in items:
            out_file.write(f"{k} {v}\n")