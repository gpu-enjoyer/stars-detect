#!/bin/bash

set -e

ORIG_DIR="$(pwd)"
PROJ_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJ_DIR"

rm -rf .venv
rm -rf __pycache__

python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -r script/requirements.txt

cd "$ORIG_DIR"
echo -e "\n install.sh DONE"
