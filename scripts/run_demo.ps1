$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$env:OMP_NUM_THREADS = "2"
$env:OPENBLAS_NUM_THREADS = "2"
python -m sentinel.demo
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m sentinel.train --train data/demo/train_synthetic.csv
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m sentinel.run --zeek data/demo/zeek.jsonl --eve data/demo/eve.jsonl
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m sentinel.evaluate
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m unittest discover -s tests -v
