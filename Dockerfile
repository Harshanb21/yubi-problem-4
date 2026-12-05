FROM python:3.12.8-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY . .
CMD ["sh", "-c", "python -m unittest discover -s tests -v && python -m src.cli audit --input data/sample_calls.jsonl --output reports/audit.json"]
