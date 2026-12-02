#!/bin/zsh
cd "$(dirname "$0")" || exit 1
python3 sync.py
echo
read "?Premi Invio per chiudere."
