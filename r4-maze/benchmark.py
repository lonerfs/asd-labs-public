import argparse
from io import BytesIO
import json
from pathlib import Path
import platform
from time import perf_counter_ns

from maze import Maze

ORDER = "ULDR"


def measure(search):
    def batch(repeats):
        start = perf_counter_ns()
        checksum = 0
        for _ in range(repeats):
            result = search()
            checksum += result.visited + len(result.path or "")
        return perf_counter_ns() - start, checksum, result

    repeats = 1
    while batch(repeats)[0] < 25_000_000:
        repeats *= 2
    for _ in range(3):
        batch(repeats)
    runs = [batch(repeats) for _ in range(7)]
    if min(run[0] for run in runs) < 10_000_000:
        repeats *= 2
        for _ in range(3):
            batch(repeats)
        runs = [batch(repeats) for _ in range(7)]
    _, _, result = runs[-1]
    return {
        "repeats": repeats,
        "samples_ms": [elapsed / repeats / 1e6 for elapsed, _, _ in runs],
        "batch_ms": [elapsed / 1e6 for elapsed, _, _ in runs],
        "checksum": [checksum for _, checksum, _ in runs],
        "visited": result.visited,
        "peak": result.peak,
        "length": len(result.path) if result.path is not None else None,
    }


def run_case(maze, name):
    return {"name": name, "width": maze.width, "height": maze.height,
            "free": sum(len(row) - row.count(4) for row in maze.rows),
            "dfs": measure(maze.dfs), "bfs": measure(maze.bfs)}


def main():
    parser = argparse.ArgumentParser(description="Measure DFS and BFS independently")
    parser.add_argument("bench", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    files = sorted(args.bench.glob("maze_*.txt"))
    if not files:
        parser.error("no maze_*.txt files found")
    results = {"python": platform.python_version(), "order": ORDER, "bench": [], "memory": []}
    for path in files:
        _, _, grid = path.read_bytes().partition(b"\n")
        maze = Maze.read(BytesIO(f"ORDER {ORDER}\n".encode() + grid))
        results["bench"].append(run_case(maze, path.name))
        print(path.name, flush=True)

    side = 64
    corridor = Maze([bytes([10] + [2] * (side**2 - 2) + [9])], ORDER, (0, 0), (0, side**2 - 1))
    open_rows = [bytes([2]) * side for _ in range(side)]
    open_rows[0] = bytes([10]) + open_rows[0][1:]
    open_rows[-1] = open_rows[-1][:-1] + bytes([9])
    room = Maze(open_rows, ORDER, (0, 0), (side - 1, side - 1))
    results["memory"] = [run_case(corridor, "corridor"), run_case(room, "open")]
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
