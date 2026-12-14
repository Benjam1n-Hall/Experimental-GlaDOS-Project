#!/bin/bash
export PYTHONUNBUFFERED=1
cd "$(dirname "$0")"
source venv/bin/activate
python3 main.py
