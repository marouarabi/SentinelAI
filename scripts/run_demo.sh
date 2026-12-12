#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
python -m sentinel.demo
python -m sentinel.train --train data/demo/train_synthetic.csv
python -m sentinel.run --zeek data/demo/zeek.jsonl --eve data/demo/eve.jsonl
python -m sentinel.evaluate
python -m unittest discover -s tests -v
