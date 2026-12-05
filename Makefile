.PHONY: test run benchmark
test:
	python -m unittest discover -s tests -v
run:
	python -m src.cli audit --input data/sample_calls.jsonl --output reports/audit.json
benchmark:
	python -m src.cli benchmark --calls 10000 --workers 4
