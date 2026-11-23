# ДЗ1. Ассоциативный контейнер

Реализация словаря (ключ-значение) тремя структурами:
1. **HashTable**: хеш-таблица с двойным хешированием и надгробиями.
2. **BST**: обычное бинарное дерево поиска (итеративное).
3. **RBTree**: Красно-черное дерево.

## Как запустить тесты (Драйвер)
```bash
python src/main.py --impl hash tests/input.txt out.txt
python src/main.py --impl bst tests/input.txt out.txt
python src/main.py --impl tree tests/input.txt out.txt
```

## Генератор коллизий

Атака на полиномиальный хеш:

```
python attack/generate_collisions.py 1000 78698
```

## Бенчмарк

```
python benchmark.py
