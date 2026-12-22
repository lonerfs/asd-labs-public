from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from classifier import (
    cosine_distance,
    create_r3_vocab,
    extract_word_counts,
    extract_word_set,
    jaccard_distance,
    majority_label,
    sym_diff_distance,
)
from main import VARIANT_SEED, is_valid_label, parse_k_header, select_neighbors, strip_line_ends_and_ws

try:
    import gen_2 as gen_mod
except ImportError:
    gen_mod = None


def parse_out_labels(out_path: Path) -> list[str]:
    labels: list[str] = []
    for line in out_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) >= 3 and parts[0] == "Q":
            labels.append(parts[2])
    return labels


def load_dataset(path: Path) -> tuple[int, list[tuple[int, str, bytes]], list[bytes]]:
    raw_lines = path.read_bytes().split(b"\n")
    non_empty = []
    for idx_zero, raw in enumerate(raw_lines):
        trimmed = strip_line_ends_and_ws(raw)
        if trimmed:
            non_empty.append((idx_zero + 1, raw, trimmed))
    k_val = parse_k_header(non_empty[0][2]) or 5
    train_raw: list[tuple[int, str, bytes]] = []
    query_raw: list[bytes] = []
    mode = "TRAIN"
    for line_no, raw_line, trimmed in non_empty[2:]:
        if mode == "TRAIN":
            if trimmed == b"QUERY":
                mode = "QUERY"
                continue
            sep = raw_line.find(b"||")
            if sep == -1:
                continue
            lbl_raw = raw_line[:sep]
            if not is_valid_label(lbl_raw):
                continue
            train_raw.append((line_no, lbl_raw.strip(b" \t").decode("utf-8", errors="replace"), raw_line[sep + 2 :]))
        else:
            query_raw.append(raw_line)
    return k_val, train_raw, query_raw


def generate_noisy_split(
        n_train: int = 180,
        n_test: int = 180,
        seed: int = VARIANT_SEED,
) -> tuple[list[tuple[int, str, bytes]], list[tuple[str, bytes]]]:
    rng = random.Random(seed)
    labels_pool = ["ham"] * 5 + ["spam"] * 3 + ["phish"] * 2
    shared_words = ["письмо", "сегодня", "доступ", "обновление", "проверка", "срочно", "данные", "сервис"]
    pools = {
        "ham": ["отчёт", "встреча", "проект", "сервер", "задачи", "календарь", "документы", "релиз"],
        "spam": ["скидка", "кредит", "акция", "бонус", "выиграли", "бесплатно", "распродажа", "приз"],
        "phish": ["пароль", "логин", "верификация", "блокировка", "реквизиты", "облако", "ссылка", "аккаунт"],
    }

    def make_msg(lbl: str) -> bytes:
        words: list[str] = []
        for _ in range(rng.randint(6, 12)):
            r = rng.random()
            if r < 0.35:
                words.append(rng.choice(pools[lbl]))
            elif r < 0.65:
                words.append(rng.choice(shared_words))
            elif r < 0.80:
                other = rng.choice([c for c in pools if c != lbl])
                words.append(rng.choice(pools[other]))
            else:
                words.append(f"w{rng.randrange(120)}")
        return " ".join(words).encode("utf-8")

    train = [(i + 3, lbl := rng.choice(labels_pool), make_msg(lbl)) for i in range(n_train)]
    test = [(lbl := rng.choice(labels_pool), make_msg(lbl)) for _ in range(n_test)]
    return train, test


def eval_confusion_matrix(ks: list[int]) -> None:
    train_raw, test_labeled = generate_noisy_split(n_train=180, n_test=180, seed=VARIANT_SEED)
    vocab = create_r3_vocab(seed=VARIANT_SEED, load_factor=0.5)
    train_sets = [(ln, lbl, extract_word_set(txt, vocab)) for ln, lbl, txt in train_raw]
    test_sets = [(true_lbl, extract_word_set(txt, vocab)) for true_lbl, txt in test_labeled]

    labels = ["ham", "spam", "phish"]
    print("\n=== ПУНКТ 3: Матрица ошибок (3 класса: ham / spam / phish) при разных k ===")
    for k in ks:
        matrix = {true_l: {pred_l: 0 for pred_l in labels} for true_l in labels}
        correct = 0
        for true_lbl, q_set in test_sets:
            cands = [(sym_diff_distance(q_set, t_set), ln, lbl) for ln, lbl, t_set in train_sets]
            top_k = select_neighbors(cands, k, method="heap", seed=VARIANT_SEED)
            pred_lbl = majority_label(top_k)
            matrix[true_lbl][pred_lbl] += 1
            if pred_lbl == true_lbl:
                correct += 1

        fp_ham_to_bad = matrix["ham"]["spam"] + matrix["ham"]["phish"]
        fn_bad_to_ham = matrix["spam"]["ham"] + matrix["phish"]["ham"]
        print(
            f"\nK={k} | accuracy={correct}/{len(test_sets)} ({correct / len(test_sets):.1%}) "
            f"| FP(ham->spam/phish)={fp_ham_to_bad} | FN(spam/phish->ham)={fn_bad_to_ham}"
        )
        print("  true\\pred |   ham |  spam | phish")
        for tl in labels:
            print(f"  {tl:9s} | {matrix[tl]['ham']:5d} | {matrix[tl]['spam']:5d} | {matrix[tl]['phish']:5d}")


def demo_evasion_attack() -> None:
    print("\n=== ПУНКТ 4: Демонстрация атаки уклонения (evasion attack) ===")
    train_raw, _ = generate_noisy_split(n_train=240, n_test=10, seed=VARIANT_SEED)
    vocab = create_r3_vocab(seed=VARIANT_SEED, load_factor=0.5)
    train_sets = [(ln, lbl, extract_word_set(txt, vocab)) for ln, lbl, txt in train_raw]

    clean_phish = "пароль логин верификация блокировка аккаунт ссылка реквизиты".encode("utf-8")
    # Та же суть для человека, но добавлены слова из ham и подменены отдельные буквы на латиницу (а->a, е->e, о->o)
    evasion_phish = (
        "отчёт встреча проект сервер задачи календарь документы релиз "
        "pароль логин вeрификация аккаунт ссылка".encode("utf-8")
    )

    for title, msg in [("Исходный phish", clean_phish), ("Атака уклонения", evasion_phish)]:
        qs = extract_word_set(msg, vocab)
        cands = [(sym_diff_distance(qs, ts), ln, lbl) for ln, lbl, ts in train_sets]
        pred = majority_label(select_neighbors(cands, k=7, method="heap", seed=VARIANT_SEED))
        print(f"  {title:18s} -> pred={pred:5s} | text={msg.decode('utf-8')}")


def compare_metrics_on_file(path: Path, truth_labels: list[str] | None = None, k: int = 5, max_examples: int = 3) -> int:
    _, train_raw, query_raw = load_dataset(path)
    vocab = create_r3_vocab(seed=VARIANT_SEED, load_factor=0.5)
    train_sets = [(ln, lbl, extract_word_set(txt, vocab)) for ln, lbl, txt in train_raw]
    query_sets = [extract_word_set(q, vocab) for q in query_raw]
    train_cnts = [(ln, lbl, extract_word_counts(txt, vocab)) for ln, lbl, txt in train_raw]
    query_cnts = [extract_word_counts(q, vocab) for q in query_raw]

    found = 0
    for idx, q_raw in enumerate(query_raw):
        qs = query_sets[idx]
        qc = query_cnts[idx]

        p_sym = majority_label(select_neighbors([(sym_diff_distance(qs, ts), ln, lbl) for ln, lbl, ts in train_sets], k, "heap"))
        p_jac = majority_label(select_neighbors([(jaccard_distance(qs, ts), ln, lbl) for ln, lbl, ts in train_sets], k, "heap"))
        p_cos = majority_label(select_neighbors([(cosine_distance(qc, tc), ln, lbl) for ln, lbl, tc in train_cnts], k, "heap"))

        truth = truth_labels[idx] if truth_labels and idx < len(truth_labels) else None
        if len({p_sym, p_jac, p_cos}) > 1:
            print(f"[{path.name} q#{idx + 1}] ref_sym_k={truth or '?'} | sym={p_sym} | jaccard={p_jac} | cosine={p_cos}")
            print(f"  text: {q_raw.decode('utf-8', errors='replace')[:180]}")
            found += 1
            if found >= max_examples:
                break
    return found


def main() -> None:
    print("=== ПУНКТ 1: Сравнение sym_diff, jaccard и cosine на тестах ===")
    p_in = ROOT_DIR / "personal.in"
    p_out = ROOT_DIR / "personal.out"
    if p_in.exists() and p_out.exists():
        k_pers, _, _ = load_dataset(p_in)
        truth = parse_out_labels(p_out)
        compare_metrics_on_file(p_in, truth_labels=truth, k=k_pers, max_examples=5)

    tests_dir = ROOT_DIR / "tests"
    if tests_dir.exists():
        for tf in sorted(tests_dir.glob("*.in"))[:14]:
            k_tf, _, _ = load_dataset(tf)
            out_tf = tf.with_suffix(".out")
            truth = parse_out_labels(out_tf) if out_tf.exists() else None
            compare_metrics_on_file(tf, truth_labels=truth, k=k_tf, max_examples=3)

    eval_confusion_matrix(ks=[1, 3, 7, 15])
    demo_evasion_attack()


if __name__ == "__main__":
    main()