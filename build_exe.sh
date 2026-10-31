#!/usr/bin/env bash
if [[ "$(uname -s)" == "Darwin" ]]; then
    pyinstaller --windowed --name CrimsonKeyRebind rebind_crimson.py
else
    pyinstaller --onefile --windowed --name CrimsonKeyRebind rebind_crimson.py
fi
