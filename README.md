# Инструкция по запуску

Скачайте репозиторий целиком. Требуется 64-битный Python 3.13 или 3.14 (установщик также принимает 3.11 и 3.12), интернет для первой установки зависимостей. Команды выполняются из корневой папки проекта. Активация окружения не требуется.

## Windows (PowerShell)

Установка зависимостей, тесты, сжатие и восстановление `data/enwik5` одной командой:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Run
```

Если Python запускается командой `python`, альтернативный запуск:

```powershell
python setup_env.py --run
```

Повторный запуск без установки:

```powershell
.\.venv\Scripts\python.exe codec.py both
```

Раздельный запуск:

```powershell
.\.venv\Scripts\python.exe codec.py compress
.\.venv\Scripts\python.exe codec.py decompress
```

Для другого файла используйте `codec.py compress --input путь --compressed архив.dat`, затем `codec.py decompress --compressed архив.dat --output восстановленный_файл`.

Сравнение с исходным алгоритмом (может занять несколько минут):

```powershell
.\.venv\Scripts\python.exe benchmark.py
```

## Linux

При необходимости установите пакет `python3-venv` для используемой версии Python.

```bash
bash setup.sh --run
```

Повторный запуск, раздельные режимы и сравнение:

```bash
.venv/bin/python codec.py both
.venv/bin/python codec.py compress
.venv/bin/python codec.py decompress
.venv/bin/python benchmark.py
```

## Проверка результата

Дождитесь сообщения `Identical` и завершения программы. Для `enwik5` восстановленный файл `data/enwik5_restored` должен содержать 100000 байт. Сжатый файл: `data/enwik5_improved.dat`. Декодирование этого файла выполняется через `codec.py`, а не `main.py` (исходный алгоритм). Сжимайте и восстанавливайте файл в одном окружении на одном устройстве. При ошибке декодирования новый выходной файл не записывается; ранее существовавший файл не заменяется.

Результаты `benchmark.py`: `results/benchmark.csv` и `results/benchmark.json`. Восстановленные файлы сравнения: `results/baseline.restored` и `results/improved.restored`.
