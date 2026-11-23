import sys
import argparse
import re
from hash_table import HashTable
from bst import BST
from rb_tree import RBTree

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--impl', choices=['hash', 'bst', 'tree'], required=True)
    parser.add_argument('input', type=str)
    parser.add_argument('output', type=str)
    args = parser.parse_args()

    if args.impl == 'hash':
        d = HashTable()
    elif args.impl == 'bst':
        d = BST()
    elif args.impl == 'tree':
        d = RBTree()

    with open(args.input, 'r', encoding='utf-8', errors='replace') as f_in, \
            open(args.output, 'w', encoding='utf-8') as f_out:
        for line in f_in:
            parts = line.strip().split()
            if not parts:
                continue

            cmd = parts[0]

            try:
                if cmd == 'INSERT':
                    if len(parts) != 3:
                        f_out.write("BAD\n")
                        continue
                    key = parts[1]
                    val_str = parts[2]

                    # Ограничение длины ключа
                    if len(key) > 256:
                        raise ValueError

                    #Строгая проверка (только минус и цифры, без плюсов и подчеркиваний)
                    if not re.fullmatch(r'-?[0-9]+', val_str):
                        raise ValueError

                    val = int(val_str)

                    #Лимит 64-битного знакового целого
                    if val < -9223372036854775808 or val > 9223372036854775807:
                        raise ValueError

                    res = d.insert(key, val)
                    f_out.write(f"{res}\n")

                elif cmd == 'FIND':
                    if len(parts) != 2:
                        f_out.write("BAD\n")
                        continue
                    key = parts[1]
                    if len(key) > 256:
                        raise ValueError

                    res = d.find(key)
                    if res is not None:
                        f_out.write(f"{res}\n")
                    else:
                        f_out.write("NOT_FOUND\n")

                elif cmd == 'ERASE':
                    if len(parts) != 2:
                        f_out.write("BAD\n")
                        continue
                    key = parts[1]
                    if len(key) > 256:
                        raise ValueError

                    res = d.erase(key)
                    if res:
                        f_out.write("ERASED\n")
                    else:
                        f_out.write("ABSENT\n")

                elif cmd == 'SIZE':
                    if len(parts) != 1:
                        f_out.write("BAD\n")
                        continue
                    f_out.write(f"{d.size()}\n")

                elif cmd == 'DUMP':
                    if len(parts) != 1:
                        f_out.write("BAD\n")
                        continue
                    d.dump(f_out)

                else:
                    f_out.write("BAD\n")

            except (ValueError, IndexError):
                f_out.write("BAD\n")

if __name__ == '__main__':
    main()