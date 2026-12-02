#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install -r requirements.txt
if [ -z "${MYSQL_USER:-}" ]; then
  read -r -p "MySQL username [root]: " MYSQL_USER
  MYSQL_USER="${MYSQL_USER:-root}"
fi
if [ -z "${MYSQL_PASSWORD+x}" ]; then
  read -r -s -p "MySQL password: " MYSQL_PASSWORD
  echo
fi
export MYSQL_USER MYSQL_PASSWORD
echo "Open http://127.0.0.1:${APP_PORT:-5000} in your browser."
python app.py
