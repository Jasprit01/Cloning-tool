#!/usr/bin/env bash
# Linux / macOS launcher: sets everything up once, then runs the tool.
# Usage:  bash run.sh clone --source SRC_ID --target DST_ID
cd "$(dirname "$0")" || exit 1

PY=python3
command -v python3 >/dev/null 2>&1 || PY=python
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "Python is not installed. Install Python 3.8+ first (e.g. sudo apt install python3 python3-venv python3-pip)."
  exit 1
fi

if [ ! -f .venv/.ready ]; then
  echo "First run: setting things up (needs internet, takes ~30 seconds)..."
  rm -rf .venv
  if ! "$PY" -m venv .venv; then
    echo
    echo "Could not create a virtual environment."
    echo "On Debian/Ubuntu run:  sudo apt install python3-venv python3-pip"
    exit 1
  fi
  if ! .venv/bin/python -m pip install --quiet --upgrade pip || ! .venv/bin/python -m pip install --quiet -r requirements.txt; then
    echo
    echo "Installing the requirements failed. Check your internet connection and run again."
    exit 1
  fi
  touch .venv/.ready
fi

exec .venv/bin/python server_cloner.py "$@"
