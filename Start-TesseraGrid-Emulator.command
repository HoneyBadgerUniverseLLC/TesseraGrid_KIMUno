#!/bin/bash
set -e
cd "$(dirname "$0")"
make all manual
exec .venv/bin/python tools/run_emulator.py "$@"
