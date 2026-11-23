import sys
import random

def solve():
    # Находим базовые блоки A и B с одинаковым хешем
    # h(A) == h(B) mod 2^32
    # A: [98, 97] -> 'ba'
    # B: [97, 128] -> 'a\x80'
    A = "ba"
    B = b'a\x80'.decode('latin1')
    
    if len(sys.argv) < 3:
        print("Usage: generate_collisions.py <N> <seed>")
        sys.exit(1)
        
    N = int(sys.argv[1])
    seed = int(sys.argv[2])
    random.seed(seed)

    # Чтобы получить N строк, нужно сгенерировать N уникальных комбинаций
    # Длина каждого блока 2 байта. Возьмем 20 блоков (40 байт).
    # Будем кодировать число i в двоичном виде и заменять 0 на A, 1 на B.
    
    keys = set()
    while len(keys) < N:
        i = random.getrandbits(32)  # случайное число
        s = ""
        for _ in range(20):
            if i & 1:
                s += A
            else:
                s += B
            i >>= 1
        keys.add(s)
        
    for k in keys:
        print(k)
    print(N)

if __name__ == '__main__':
    solve()
