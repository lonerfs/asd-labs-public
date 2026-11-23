class DictionaryInterface:
    def insert(self, key: str, value: int) -> str:
        """Возвращает 'NEW' или 'UPDATED'"""
        raise NotImplementedError

    def find(self, key: str) -> int:
        """Возвращает значение или None"""
        raise NotImplementedError

    def erase(self, key: str) -> bool:
        """Возвращает True, если удалено, False, если не найдено"""
        raise NotImplementedError

    def size(self) -> int:
        raise NotImplementedError

    def dump(self, out_file):
        """Выводит пары по возрастанию ключа"""
        raise NotImplementedError
