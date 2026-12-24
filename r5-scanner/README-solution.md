# Р5 Сигнатурный сканер

Чуйков Н. А., ИУК6-31. Вариант 22, базовый уровень. Нужен Python 3.9 или новее.

Из папки с main.py

```powershell
python main.py --method ac personal.in personal.out
python main.py --method naive personal.in personal-naive.out
python main.py --bench --method ac personal.in personal.out
python benchmark.py benchmark-results.json
```

`main.py` разбирает файл и записывает ответы. `scanner.py` содержит наивный поиск, вершину бора и автомат Ахо-Корасика. Данные после маркера `DATA` сохраняются побайтово. Флаг `--bench` выводит время чтения, построения и поиска в терминал. В `example.in` есть перекрывающиеся вхождения и повтор сигнатуры.
