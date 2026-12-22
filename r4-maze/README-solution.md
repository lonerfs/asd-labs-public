# Р4 Поиск пути в лабиринте

Чуйков Н. А., ИУК6-31. Вариант 22, порядок ULDR. Базовый уровень. Нужен Python 3.10 или новее.

Из папки с работой:

```powershell
python main.py personal.in personal.out --draw personal --bench
python benchmark.py bench benchmark-results.json
```

Без `--draw` записывается только текстовый ответ. Флаг `--draw personal` создаёт `personal-dfs.bmp` и `personal-bfs.bmp`. Старт зелёный, выход красный. Флаг `--bench` печатает время каждого обхода и пиковый размер стека или очереди.

Класс `Maze` читает поле, вычисляет соседей и выполняет обходы. В `main.py` находится запуск программы, в `picture.py` — запись BMP. `example.in` показывает, как DFS находит обходной маршрут при близком выходе.
