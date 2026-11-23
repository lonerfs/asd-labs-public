from interface import DictionaryInterface

def default_hash(s: str) -> int:
    #Полиномиальный хеш по основанию 31 mod 2^32
    h = 0
    for b in s.encode('utf-8'):
        h = (h * 31 + b) & 0xFFFFFFFF
    return h

class HashTable(DictionaryInterface):
    def __init__(self, hash_func=default_hash):
        self.hash_func = hash_func
        self.capacity = 8
        self.size_val = 0
        self.tombstones = 0
        self.TOMBSTONE = object()
        self.keys = [None] * self.capacity
        self.values = [None] * self.capacity

    def _h2(self, h: int) -> int:
        #h2 берется из того же h, делаем нечетным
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
        #Порог заполнения с учетом надгробий (50%)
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
        items = [(k, v) for k, v in zip(self.keys, self.values)
                 if k is not None and k is not self.TOMBSTONE]
        items.sort(key=lambda x: x[0].encode('utf-8'))

        out_file.write("DUMP\n")
        out_file.write(f"{len(items)}\n")
        for k, v in items:
            out_file.write(f"{k} {v}\n")