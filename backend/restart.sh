#!/usr/bin/env bash
# restart.sh — исправляет окружение и перезапускает сервер платформы
set -e
echo "[1/3] Проверка и установка библиотек..."
python3 -m pip install -q --disable-pip-version-check openpyxl pandas xlrd pymupdf python-docx
echo "      OK"
echo "[2/3] Остановка предыдущих экземпляров..."
pkill -f uvicorn 2>/dev/null || true
sleep 2
echo "[3/3] Запуск сервера..."
cd /workspaces/BildPlat.form/backend && uvicorn main:app --host 0.0.0.0 --port 8000
