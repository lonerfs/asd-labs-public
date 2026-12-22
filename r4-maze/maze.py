from collections import deque
from dataclasses import dataclass

STEPS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
CODES = {b"4": 4, b"2": 2, b"10": 10, b"9": 9}


class MazeError(ValueError):
    def __init__(self, number, code):
        super().__init__(f"ERROR {number} {code}")


@dataclass
class SearchResult:
    path: str | None
    visited: int
    peak: int

    def line(self, name):
        if self.path is None:
            return f"{name} NO {self.visited}"
        return f"{name} {len(self.path)} {self.visited} {self.path}"


class Maze:
    def __init__(self, rows, order, start, exit_cell):
        self.rows = rows
        self.height = len(rows)
        self.width = len(rows[0])
        self.order = order
        self.start = start
        self.exit = exit_cell

    @classmethod
    def read(cls, source):
        rows = []
        order = None
        start = exit_cell = None
        number = 0

        for number, line in enumerate(source, 1):
            if order is None:
                parts = line.split(None, 2)
                if not parts:
                    continue
                if (len(parts) != 2 or parts[0] != b"ORDER" or
                        len(parts[1]) != 4 or set(parts[1]) != set(b"UDLR")):
                    raise MazeError(number, "bad_header")
                order = parts[1].decode("ascii")
                continue

            parts = line.split()
            if not parts:
                continue
            if rows and len(parts) != len(rows[0]):
                raise MazeError(number, "bad_row")
            try:
                row = bytes(CODES[part] for part in parts)
            except KeyError:
                raise MazeError(number, "bad_row") from None

            for col, code in enumerate(row):
                if code == 10:
                    if start is not None:
                        raise MazeError(number, "bad_markers")
                    start = (len(rows), col)
                elif code == 9:
                    if exit_cell is not None:
                        raise MazeError(number, "bad_markers")
                    exit_cell = (len(rows), col)
            rows.append(row)

        if order is None:
            raise MazeError(number + 1, "bad_header")
        if start is None or exit_cell is None:
            raise MazeError(number + 1, "bad_markers")
        return cls(rows, order, start, exit_cell)

    def neighbors(self, cell):
        row, col = cell
        for direction in self.order:
            dr, dc = STEPS[direction]
            nr, nc = row + dr, col + dc
            if 0 <= nr < self.height and 0 <= nc < self.width and self.rows[nr][nc] != 4:
                yield (nr, nc), direction

    def dfs(self):
        seen = {self.start}
        stack = [self.neighbors(self.start)]
        path = []
        peak = 1

        while stack:
            step = next(stack[-1], None)
            if step is None:
                stack.pop()
                if path:
                    path.pop()
                continue
            cell, direction = step
            if cell in seen:
                continue
            seen.add(cell)
            path.append(direction)
            if cell == self.exit:
                return SearchResult("".join(path), len(seen), max(peak, len(path) + 1))
            stack.append(self.neighbors(cell))
            peak = max(peak, len(stack))
        return SearchResult(None, len(seen), peak)

    def bfs(self):
        queue = deque([self.start])
        parents = {self.start: None}
        visited = 0
        peak = 1

        while queue:
            cell = queue.popleft()
            visited += 1
            if cell == self.exit:
                path = []
                while cell != self.start:
                    cell, direction = parents[cell]
                    path.append(direction)
                return SearchResult("".join(reversed(path)), visited, peak)

            for neighbor, direction in self.neighbors(cell):
                if neighbor not in parents:
                    parents[neighbor] = (cell, direction)
                    queue.append(neighbor)
            peak = max(peak, len(queue))
        return SearchResult(None, visited, peak)
