class MaxHeapK:
    def __init__(self, k: int) -> None:
        self.k = max(0, k)
        self._data: list[tuple[int, int, str]] = []

    def __len__(self) -> int:
        return len(self._data)

    def _sift_up(self, idx: int) -> None:
        while idx > 0:
            parent = (idx - 1) >> 1
            if self._data[idx] > self._data[parent]:
                self._data[idx], self._data[parent] = self._data[parent], self._data[idx]
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        n = len(self._data)
        while True:
            largest = idx
            left = (idx << 1) + 1
            right = left + 1
            if left < n and self._data[left] > self._data[largest]:
                largest = left
            if right < n and self._data[right] > self._data[largest]:
                largest = right
            if largest != idx:
                self._data[idx], self._data[largest] = self._data[largest], self._data[idx]
                idx = largest
            else:
                break

    def push(self, item: tuple[int, int, str]) -> None:
        if self.k == 0:
            return
        if len(self._data) < self.k:
            self._data.append(item)
            self._sift_up(len(self._data) - 1)
        elif item < self._data[0]:
            self._data[0] = item
            self._sift_down(0)

    def sorted_result(self) -> list[tuple[int, int, str]]:
        arr = list(self._data)
        res: list[tuple[int, int, str]] = []
        end = len(arr) - 1
        while end >= 0:
            arr[0], arr[end] = arr[end], arr[0]
            res.append(arr[end])
            end -= 1
            idx = 0
            while True:
                largest = idx
                left = (idx << 1) + 1
                right = left + 1
                if left <= end and arr[left] > arr[largest]:
                    largest = left
                if right <= end and arr[right] > arr[largest]:
                    largest = right
                if largest != idx:
                    arr[idx], arr[largest] = arr[largest], arr[idx]
                    idx = largest
                else:
                    break
        res.reverse()
        return res