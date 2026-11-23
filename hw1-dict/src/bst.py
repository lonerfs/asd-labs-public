from interface import DictionaryInterface

class BSTNode:
    __slots__ = ('key', 'value', 'left', 'right')
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.left = None
        self.right = None

class BST(DictionaryInterface):
    def __init__(self):
        self.root = None
        self.size_val = 0

    def insert(self, key: str, value: int) -> str:
        if self.root is None:
            self.root = BSTNode(key, value)
            self.size_val += 1
            return 'NEW'

        curr = self.root
        while True:
            if key == curr.key:
                curr.value = value
                return 'UPDATED'
            elif key < curr.key:
                if curr.left is None:
                    curr.left = BSTNode(key, value)
                    self.size_val += 1
                    return 'NEW'
                curr = curr.left
            else:
                if curr.right is None:
                    curr.right = BSTNode(key, value)
                    self.size_val += 1
                    return 'NEW'
                curr = curr.right

    def find(self, key: str):
        curr = self.root
        while curr is not None:
            if key == curr.key:
                return curr.value
            elif key < curr.key:
                curr = curr.left
            else:
                curr = curr.right
        return None

    def erase(self, key: str) -> bool:
        parent = None
        curr = self.root

        while curr is not None and curr.key != key:
            parent = curr
            if key < curr.key:
                curr = curr.left
            else:
                curr = curr.right

        if curr is None:
            return False

        # Случай 1 и 2: 0 или 1 ребенок
        if curr.left is None or curr.right is None:
            new_curr = curr.left if curr.left is not None else curr.right
            if parent is None:
                self.root = new_curr
            elif curr == parent.left:
                parent.left = new_curr
            else:
                parent.right = new_curr
        else:
            # Случай 3: 2 ребенка (ищем преемника)
            p = None
            temp = curr.right
            while temp.left is not None:
                p = temp
                temp = temp.left

            curr.key = temp.key
            curr.value = temp.value

            if p is not None:
                p.left = temp.right
            else:
                curr.right = temp.right

        self.size_val -= 1
        return True

    def size(self) -> int:
        return self.size_val

    def dump(self, out_file):
        out_file.write("DUMP\n")
        out_file.write(f"{self.size_val}\n")
        if self.root is not None:
            stack = []
            curr = self.root
            while stack or curr:
                while curr:
                    stack.append(curr)
                    curr = curr.left
                curr = stack.pop()
                out_file.write(f"{curr.key} {curr.value}\n")
                curr = curr.right