import argparse
from pathlib import Path
import sys
from time import perf_counter_ns

from scanner import AhoCorasick, naive_search


class InputError(ValueError):
    def __init__(self, line):
        super().__init__(f"ERROR {line} bad_header")


def read_input(source):
    signatures = []
    header = False
    number = 0
    for number, line in enumerate(source, 1):
        line = line.removesuffix(b"\n").removesuffix(b"\r")
        if not header:
            plain = line.strip(b" \t")
            if not plain:
                continue
            if plain != b"SIGNATURES":
                raise InputError(number)
            header = True
        elif line == b"DATA":
            return signatures, source.read()
        elif line:
            signatures.append(line)
    raise InputError(number + 1)


def main():
    parser = argparse.ArgumentParser(description="Byte signature scanner")
    parser.add_argument("--method", choices=("naive", "ac"), required=True)
    parser.add_argument("--bench", action="store_true", help="print stage timings to stderr")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.exists() and args.input.samefile(args.output):
            parser.error("input and output refer to the same file")
        start = perf_counter_ns()
        with args.input.open("rb") as source:
            try:
                patterns, data = read_input(source)
            except InputError as error:
                args.output.write_text(f"{error}\n", encoding="ascii")
                return 0
        after_read = perf_counter_ns()

        if args.method == "ac":
            scanner = AhoCorasick(patterns, len(data))
            after_build = perf_counter_ns()
            answers = scanner.search(data)
        else:
            after_build = after_read
            answers = naive_search(patterns, data)
        after_search = perf_counter_ns()
        with args.output.open("wb") as target:
            for count, first in answers:
                target.write(b"%d %d\n" % (count, first))

        if args.bench:
            print(f"read_ms={(after_read - start)/1e6:.3f} "
                  f"build_ms={(after_build - after_read)/1e6:.3f} "
                  f"search_ms={(after_search - after_build)/1e6:.3f}", file=sys.stderr)
    except (OSError, MemoryError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
