test:
	pytest

lint:
	ruff check .

format:
	black .
