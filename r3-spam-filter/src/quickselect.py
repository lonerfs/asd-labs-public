import random


def select_top_k(
        candidates: list[tuple[int, int, str]],
        k: int,
        seed: int = 78698,
) -> list[tuple[int, int, str]]:
    n = len(candidates)
    if k <= 0 or n == 0:
        return []
    if k >= n:
        return sorted(candidates)

    rng = random.Random(seed)
    arr = list(candidates)
    target = k - 1
    left, right = 0, n - 1

    while left <= right:
        if left == right:
            break
        pivot_idx = rng.randint(left, right)
        pivot = arr[pivot_idx]
        arr[pivot_idx], arr[right] = arr[right], arr[pivot_idx]

        store = left
        for i in range(left, right):
            if arr[i] < pivot:
                arr[store], arr[i] = arr[i], arr[store]
                store += 1
        arr[store], arr[right] = arr[right], arr[store]

        if store == target:
            break
        elif target < store:
            right = store - 1
        else:
            left = store + 1

    return sorted(arr[:k])