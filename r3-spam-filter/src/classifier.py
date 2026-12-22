from __future__ import annotations

import math

from hash_table import DoubleHashingTable, poly_hash64


def extract_word_set(raw: bytes, vocab: DoubleHashingTable) -> list[int]:
    """Разбирает байтовую строку в отсортированный список уникальных ID слов по io-format.md."""
    n = len(raw)
    i = 0
    word_ids: list[int] = []
    buf = bytearray()

    def flush_word() -> None:
        if not buf:
            return
        w = bytes(buf)
        buf.clear()
        idx = vocab.get(w)
        if idx is None:
            idx = len(vocab)
            vocab.insert(w, idx)
        word_ids.append(idx)

    while i < n:
        b = raw[i]
        if 0x30 <= b <= 0x39 or 0x61 <= b <= 0x7A:
            buf.append(b)
            i += 1
        elif 0x41 <= b <= 0x5A:
            buf.append(b + 0x20)
            i += 1
        elif b == 0xD0 and i + 1 < n:
            b2 = raw[i + 1]
            if 0xB0 <= b2 <= 0xBF:
                buf.append(0xD0)
                buf.append(b2)
                i += 2
            elif 0x90 <= b2 <= 0x9F:
                buf.append(0xD0)
                buf.append(b2 + 0x20)
                i += 2
            elif 0xA0 <= b2 <= 0xAF:
                buf.append(0xD1)
                buf.append(b2 - 0x20)
                i += 2
            elif b2 == 0x81:
                buf.append(0xD1)
                buf.append(0x91)
                i += 2
            else:
                flush_word()
                i += 1
        elif b == 0xD1 and i + 1 < n:
            b2 = raw[i + 1]
            if 0x80 <= b2 <= 0x8F:
                buf.append(0xD1)
                buf.append(b2)
                i += 2
            elif b2 == 0x91:
                buf.append(0xD1)
                buf.append(0x91)
                i += 2
            else:
                flush_word()
                i += 1
        else:
            flush_word()
            i += 1

    flush_word()
    if not word_ids:
        return []
    word_ids.sort()
    unique_ids = [word_ids[0]]
    for wid in word_ids[1:]:
        if wid != unique_ids[-1]:
            unique_ids.append(wid)
    return unique_ids


def sym_diff_distance(a: list[int], b: list[int]) -> int:
    """Вычисляет |A| + |B| - 2 * |A ∩ B| по двум отсортированным спискам ID."""
    ia = 0
    ib = 0
    na = len(a)
    nb = len(b)
    inter = 0
    while ia < na and ib < nb:
        va = a[ia]
        vb = b[ib]
        if va == vb:
            inter += 1
            ia += 1
            ib += 1
        elif va < vb:
            ia += 1
        else:
            ib += 1
    return na + nb - 2 * inter


def jaccard_distance(a: list[int], b: list[int]) -> float:
    """Метрика повышенного уровня: 1 - |A ∩ B| / |A ∪ B|."""
    if not a and not b:
        return 0.0
    ia = ib = inter = 0
    na, nb = len(a), len(b)
    while ia < na and ib < nb:
        if a[ia] == b[ib]:
            inter += 1
            ia += 1
            ib += 1
        elif a[ia] < b[ib]:
            ia += 1
        else:
            ib += 1
    union = na + nb - inter
    return 1.0 - (inter / union if union else 0.0)

def extract_word_counts(raw: bytes, vocab: DoubleHashingTable) -> dict[int, int]:
    """Разбирает байтовую строку в словарь {word_id: частота_в_документе}."""
    n = len(raw)
    i = 0
    counts: dict[int, int] = {}
    buf = bytearray()

    def flush_word() -> None:
        if not buf:
            return
        w = bytes(buf)
        buf.clear()
        idx = vocab.get(w)
        if idx is None:
            idx = len(vocab)
            vocab.insert(w, idx)
        counts[idx] = counts.get(idx, 0) + 1

    while i < n:
        b = raw[i]
        if 0x30 <= b <= 0x39 or 0x61 <= b <= 0x7A:
            buf.append(b)
            i += 1
        elif 0x41 <= b <= 0x5A:
            buf.append(b + 0x20)
            i += 1
        elif b == 0xD0 and i + 1 < n:
            b2 = raw[i + 1]
            if 0xB0 <= b2 <= 0xBF:
                buf.append(0xD0)
                buf.append(b2)
                i += 2
            elif 0x90 <= b2 <= 0x9F:
                buf.append(0xD0)
                buf.append(b2 + 0x20)
                i += 2
            elif 0xA0 <= b2 <= 0xAF:
                buf.append(0xD1)
                buf.append(b2 - 0x20)
                i += 2
            elif b2 == 0x81:
                buf.append(0xD1)
                buf.append(0x91)
                i += 2
            else:
                flush_word()
                i += 1
        elif b == 0xD1 and i + 1 < n:
            b2 = raw[i + 1]
            if 0x80 <= b2 <= 0x8F:
                buf.append(0xD1)
                buf.append(b2)
                i += 2
            elif b2 == 0x91:
                buf.append(0xD1)
                buf.append(0x91)
                i += 2
            else:
                flush_word()
                i += 1
        else:
            flush_word()
            i += 1

    flush_word()
    return counts


def cosine_distance(a: dict[int, int], b: dict[int, int]) -> float:
    """Косинусное расстояние на частотах слов: 1 - (a·b) / (||a|| * ||b||)."""
    if not a and not b:
        return 0.0
    if not a or not b:
        return 1.0
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 1.0
    if len(a) > len(b):
        a, b = b, a
    dot = sum(cnt * b[wid] for wid, cnt in a.items() if wid in b)
    sim = dot / (norm_a * norm_b)
    if sim < 0.0:
        sim = 0.0
    elif sim > 1.0:
        sim = 1.0
    return 1.0 - sim

def compute_idf(docs: list[list[int]], vocab_size: int) -> list[float]:
    """Считает IDF сглаженный для каждого word_id по обучающей выборке."""
    n_docs = max(1, len(docs))
    df = [0] * vocab_size
    for doc_ids in docs:
        for wid in doc_ids:
            df[wid] += 1
    return [math.log((1.0 + n_docs) / (1.0 + c)) + 1.0 for c in df]


def majority_label(neighbors: list[tuple[int, int, str]]) -> str:
    """Возвращает метку большинства; при ничьей — встреченную раньше в списке соседей."""
    counts: dict[str, int] = {}
    first_pos: dict[str, int] = {}
    for pos, (_, _, label) in enumerate(neighbors):
        counts[label] = counts.get(label, 0) + 1
        if label not in first_pos:
            first_pos[label] = pos

    best_label = neighbors[0][2]
    best_count = -1
    best_pos = len(neighbors) + 1
    for label, cnt in counts.items():
        pos = first_pos[label]
        if cnt > best_count or (cnt == best_count and pos < best_pos):
            best_label = label
            best_count = cnt
            best_pos = pos
    return best_label


def create_r3_vocab(seed: int = 78698, load_factor: float = 0.5) -> DoubleHashingTable:
    return DoubleHashingTable(
        hash_fn=lambda b: poly_hash64(b, base=31, seed=seed),
        initial_capacity=8,
        load_factor_threshold=load_factor,
    )