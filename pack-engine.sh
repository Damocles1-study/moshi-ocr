#!/bin/bash
set -eu
cd "$(dirname "$0")"
.venv/bin/pyinstaller --noconfirm --distpath build/dist --workpath build/tmp --specpath build --name MoshiEngine \
  --exclude-module torch --exclude-module scipy --exclude-module matplotlib --exclude-module sklearn --exclude-module pandas --exclude-module tkinter --exclude-module sympy --exclude-module IPython --exclude-module pytest \
  --add-data "$PWD/models:models" --add-data "$PWD/web:web" server.py
