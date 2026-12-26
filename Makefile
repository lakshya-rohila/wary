PY ?= .venv/bin/python

.PHONY: setup data train export train-small export-small eval all test web clean

setup:            ## create venv and install everything
	uv venv && uv pip install -e ".[dev,train]"

data:             ## download public datasets + build train/val/test splits
	$(PY) training/download_data.py
	$(PY) training/prepare.py

train:            ## train wary-tiny (sweeps C on validation)
	$(PY) training/train_tiny.py

export:           ## prune + quantize into src/wary/weights/wary-tiny.json.gz and web/
	$(PY) training/export.py

train-small:      ## fine-tune wary-small (transformer; MPS/CUDA/CPU, a few minutes)
	$(PY) training/train_small.py --epochs 10

export-small:     ## ONNX fp32 + int8 export and threshold calibration → artifacts/wary-small/
	$(PY) training/export_small.py

eval:             ## evaluate the shipped models on test sets → reports/metrics.md
	$(PY) training/evaluate.py

all: data train export train-small export-small eval

test:
	$(PY) -m pytest -q

web:              ## serve the offline demo at http://localhost:8000
	cd web && $(PY) -m http.server 8000

clean:
	rm -rf artifacts .pytest_cache
