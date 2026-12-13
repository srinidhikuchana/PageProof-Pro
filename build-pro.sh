#!/bin/sh
set -eu
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r advanced.txt
python -c "from hybrid import engines; engines()"
