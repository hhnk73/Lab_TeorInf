# Инструкция по запуску

Требуется Python 3.13. Все команды выполняются из корневой папки проекта. Для сжатия и восстановления используйте одинаковое окружение.

## Windows (PowerShell)

### 1. Создание окружения

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

### 2. Запуск тестов

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_codec.py
```

### 3. Сжатие и восстановление файла enwik5

```powershell
.\.venv\Scripts\python.exe codec.py both --config 80 4 320 4 251
```

### 4. Сравнение с бейзлайном

```powershell
.\.venv\Scripts\python.exe benchmark.py
```

Результаты сравнения сохраняются в `results/benchmark.csv` и `results/benchmark.json`.

## Linux

```bash
bash setup.sh
.venv/bin/python -m unittest -v test_codec.py
.venv/bin/python codec.py both --config 80 4 320 4 251
.venv/bin/python benchmark.py
```
