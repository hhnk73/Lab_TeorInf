# Инструкция по запуску

Скачайте репозиторий целиком и откройте терминал в корневой папке проекта `Lab_TeorInf` (рядом с `codec.py`). Необходимы 64-битный Python 3.13 или 3.14 и интернет для первой установки зависимостей. Активировать виртуальное окружение вручную не требуется.

## Windows (PowerShell)

### 1. Создание окружения и установка зависимостей

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

Дождитесь сообщения `Environment ready`.

### 2. Проверка работоспособности

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_codec.py
```

При успешном выполнении тестов появится сообщение `OK`.

### 3. Сжатие исходного файла

```powershell
.\.venv\Scripts\python.exe codec.py compress
```

Исходный файл: `data/enwik5`. Сжатый файл: `data/enwik5_improved.dat`.

### 4. Декодирование

После завершения предыдущей команды выполните:

```powershell
.\.venv\Scripts\python.exe codec.py decompress
```

Дождитесь сообщения `SHA-256 verified` и возврата строки ввода команд. Восстановленный файл `data/enwik5_restored` должен содержать 100 000 байт.

### 5. Сравнение с бейзлайном

```powershell
.\.venv\Scripts\python.exe benchmark.py
```

Скрипт последовательно выполняет сжатие и декодирование обеими версиями алгоритма. Дождитесь окончания всех этапов: выполнение бейзлайна может занять несколько минут. Результаты сохраняются в `results/benchmark.csv` и `results/benchmark.json`.

## Linux (Bash)

При необходимости установите пакет `python3-venv` для используемой версии Python.

Выполните команды последовательно, дожидаясь завершения каждой:

```bash
# 1. Создание окружения
bash setup.sh

# 2. Тестирование
.venv/bin/python -m unittest -v test_codec.py

# 3. Сжатие
.venv/bin/python codec.py compress

# 4. Декодирование
.venv/bin/python codec.py decompress

# 5. Сравнение с бейзлайном
.venv/bin/python benchmark.py
```

Пути к файлам и признаки успешного завершения те же, что и для Windows.

## Запуск сжатия и декодирования одной командой

После установки окружения можно выполнить шаги 3–4 вместе, включая побайтовую проверку:

Windows:

```powershell
.\.venv\Scripts\python.exe codec.py both
```

Linux:

```bash
.venv/bin/python codec.py both
```

При полном совпадении исходного и восстановленного файлов появится сообщение `Identical`.

Сжимайте и декодируйте файл в одном вычислительном окружении. Для восстановления архива `enwik5_improved.dat` используйте `codec.py`, а не `main.py` (бейзлайн). Выходной файл записывается только после успешной проверки размера и SHA-256; при ошибке существующий результат не заменяется.
