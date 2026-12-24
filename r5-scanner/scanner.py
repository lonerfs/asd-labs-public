from collections import deque


def naive_search(patterns, data):
    answers = []
    for pattern in patterns:
        count = 0
        first = -1
        length = len(pattern)
        last_start = len(data) - length
        initial = pattern[0]
        for start in range(last_start + 1):
            if data[start] != initial:
                continue
            offset = 1
            while offset < length and data[start + offset] == pattern[offset]:
                offset += 1
            if offset == length:
                if count == 0:
                    first = start
                count += 1
        answers.append((count, first))
    return answers


class Node:
    __slots__ = ("children", "suffix", "output", "patterns")

    def __init__(self):
        self.children = {}
        self.suffix = 0
        self.output = 0
        self.patterns = None


class AhoCorasick:
    def __init__(self, patterns, data_size):
        self.nodes = [Node()]
        self.lengths = [len(pattern) for pattern in patterns]
        for index, pattern in enumerate(patterns):
            if self.lengths[index] > data_size:
                continue
            self._add_pattern(pattern, index)
        self._build_links()

    def _add_pattern(self, pattern, index):
        node = self.nodes[0]
        for byte in pattern:
            child = node.children.get(byte)
            if child is None:
                child = len(self.nodes)
                node.children[byte] = child
                self.nodes.append(Node())
            node = self.nodes[child]
        if node.patterns is None:
            node.patterns = []
        node.patterns.append(index)

    def _build_links(self):
        nodes = self.nodes
        queue = deque(nodes[0].children.values())
        while queue:
            parent = nodes[queue.popleft()]
            for byte, child_index in parent.children.items():
                child = nodes[child_index]
                suffix = parent.suffix
                while suffix and byte not in nodes[suffix].children:
                    suffix = nodes[suffix].suffix
                child.suffix = nodes[suffix].children.get(byte, 0)
                # output ведёт к ближайшему суффиксу, который сам является образцом.
                tail = nodes[child.suffix]
                child.output = child.suffix if tail.patterns is not None else tail.output
                queue.append(child_index)

    def search(self, data):
        nodes = self.nodes
        lengths = self.lengths
        counts = [0] * len(lengths)
        first = [-1] * len(lengths)
        state = 0

        if len(nodes) > 1:
            for position, byte in enumerate(data):
                while state and byte not in nodes[state].children:
                    state = nodes[state].suffix
                state = nodes[state].children.get(byte, 0)

                node = nodes[state]
                terminal = state if node.patterns is not None else node.output
                while terminal:
                    matched = nodes[terminal]
                    for index in matched.patterns:
                        if counts[index] == 0:
                            first[index] = position + 1 - lengths[index]
                        counts[index] += 1
                    terminal = matched.output
        return list(zip(counts, first))
