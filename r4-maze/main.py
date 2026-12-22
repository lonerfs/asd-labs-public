import argparse
from pathlib import Path
import sys
from time import perf_counter_ns

from maze import Maze, MazeError
from picture import save_maze


def main():
    parser = argparse.ArgumentParser(description="DFS and BFS in a maze")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--draw", type=Path, metavar="PREFIX",
                        help="save PREFIX-dfs.bmp and PREFIX-bfs.bmp")
    parser.add_argument("--bench", action="store_true", help="print search times to stderr")
    args = parser.parse_args()
    pictures = (
        (Path(f"{args.draw}-dfs.bmp"), Path(f"{args.draw}-bfs.bmp"))
        if args.draw is not None else ()
    )
    paths = (args.input, args.output, *pictures)
    try:
        for i, path in enumerate(paths):
            for other in paths[:i]:
                if path.resolve() == other.resolve() or (
                    path.exists() and other.exists() and path.samefile(other)
                ):
                    parser.error("input, output and image paths must be different")
        with args.input.open("rb") as source:
            try:
                maze = Maze.read(source)
            except MazeError as error:
                args.output.write_text(f"{error}\n", encoding="ascii")
                return 0

        start = perf_counter_ns()
        dfs = maze.dfs()
        after_dfs = perf_counter_ns()
        bfs = maze.bfs()
        after_bfs = perf_counter_ns()
        args.output.write_text(dfs.line("DFS") + "\n" + bfs.line("BFS") + "\n",
                               encoding="ascii")
        if pictures:
            save_maze(pictures[0], maze, dfs.path, (239, 167, 53))
            save_maze(pictures[1], maze, bfs.path, (59, 130, 212))
        if args.bench:
            print(f"DFS {(after_dfs - start) / 1e6:.3f} ms, peak {dfs.peak}", file=sys.stderr)
            print(f"BFS {(after_bfs - after_dfs) / 1e6:.3f} ms, peak {bfs.peak}", file=sys.stderr)
    except (OSError, MemoryError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
