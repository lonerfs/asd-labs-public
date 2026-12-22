MASK64 = 0xFFFFFFFFFFFFFFFF
_TOMBSTONE = object()


def poly_hash64(data: bytes, base: int = 31, seed: int = 0) -> int:
    h = seed & MASK64
    for b in data:
        h = (h * base + b) & MASK64
    return h


def default_hash64(data: bytes) -> int:
    return poly_hash64(data, base=31, seed=0)


class DoubleHashingTable:
    def __init__(
            self,
            hash_fn=default_hash64,
            initial_capacity: int = 8,
            load_factor_threshold: float = 0.5,
    ) -> None:
        cap = 8
        while cap < initial_capacity:
            cap <<= 1
        self._hash_fn = hash_fn
        self._capacity = cap
        self._load_threshold = load_factor_threshold
        self._keys: list = [None] * self._capacity
        self._values: list = [None] * self._capacity
        self._size = 0
        self._tombstones = 0

        # Статистика для отчёта и аудита
        self.resizes = 0
        self.total_probes = 0
        self.probe_ops = 0
        self.max_probes = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    def __len__(self) -> int:
        return self._size

    @property
    def load_factor(self) -> float:
        return (self._size + self._tombstones) / self._capacity

    @property
    def avg_probes(self) -> float:
        return self.total_probes / self.probe_ops if self.probe_ops else 0.0

    def _step(self, h: int) -> int:
        return ((h >> 32) | 1) & MASK64

    def _resize(self, new_capacity: int) -> None:
        old_keys = self._keys
        old_values = self._values
        self._capacity = new_capacity
        self._keys = [None] * new_capacity
        self._values = [None] * new_capacity
        self._size = 0
        self._tombstones = 0
        self.resizes += 1

        for k, v in zip(old_keys, old_values):
            if k is not None and k is not _TOMBSTONE:
                self.insert(k, v)

    def get(self, key: bytes):
        h = self._hash_fn(key)
        step = self._step(h)
        mask = self._capacity - 1
        idx = h & mask
        probes = 0

        while True:
            probes += 1
            cur_k = self._keys[idx]
            if cur_k is None:
                self.total_probes += probes
                self.probe_ops += 1
                if probes > self.max_probes:
                    self.max_probes = probes
                return None
            if cur_k is not _TOMBSTONE and cur_k == key:
                self.total_probes += probes
                self.probe_ops += 1
                if probes > self.max_probes:
                    self.max_probes = probes
                return self._values[idx]
            idx = (idx + step) & mask

    def insert(self, key: bytes, value) -> bool:
        """Вставляет новый ключ (возвращает True) или обновляет существующий (False)."""
        if (self._size + self._tombstones + 1) > self._capacity * self._load_threshold:
            self._resize(self._capacity << 1)

        h = self._hash_fn(key)
        step = self._step(h)
        mask = self._capacity - 1
        idx = h & mask
        first_tombstone = -1
        probes = 0

        while True:
            probes += 1
            cur_k = self._keys[idx]
            if cur_k is None:
                target = first_tombstone if first_tombstone != -1 else idx
                if first_tombstone != -1:
                    self._tombstones -= 1
                self._keys[target] = key
                self._values[target] = value
                self._size += 1
                self.total_probes += probes
                self.probe_ops += 1
                if probes > self.max_probes:
                    self.max_probes = probes
                return True
            if cur_k is _TOMBSTONE:
                if first_tombstone == -1:
                    first_tombstone = idx
            elif cur_k == key:
                self._values[idx] = value
                self.total_probes += probes
                self.probe_ops += 1
                if probes > self.max_probes:
                    self.max_probes = probes
                return False
            idx = (idx + step) & mask

    def items(self) -> list[tuple[bytes, object]]:
        res = []
        for k, v in zip(self._keys, self._values):
            if k is not None and k is not _TOMBSTONE:
                res.append((k, v))
        return res