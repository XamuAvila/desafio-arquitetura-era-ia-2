# `make check` roda tudo. Sem uv (ex.: no CI), instale os requirements e use `make lint test RUN=`.
RUN ?= uv run -q --no-project --python 3.12 --with-requirements app/requirements.txt --with-requirements requirements-dev.txt

.PHONY: check lint test up gate bruno

check: lint test
	$(MAKE) up gate
	$(MAKE) up bruno

lint:
	$(RUN) ruff check .
	PYTHONPATH=app $(RUN) lint-imports

test:
	$(RUN) pytest -q

# Ambiente do zero: apaga o volume do banco.
up:
	test -f .env || cp .env.example .env
	docker compose down -v
	docker compose up -d --build --wait

gate:
	python3 evals/gate.py

bruno:
	cd bruno && bru run . -r --env local
