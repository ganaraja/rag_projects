PYTHON ?= uv run

.PHONY: setup index demo eval test lint clean up down

up:
	./start.sh

down:
	./stop.sh

setup:
	uv sync --extra dev
	docker compose up -d postgres qdrant

index:
	$(PYTHON) python backend/pipeline/index_pipeline.py

run:
	$(PYTHON) uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8015 --reload

demo:
	$(MAKE) -j2 run frontend

frontend:
	cd frontend && npm install && npm run dev -- --host 0.0.0.0 --port 5188

eval:
	$(PYTHON) python backend/evals/eval_pipeline.py

test:
	$(PYTHON) pytest backend/tests
	cd frontend && npm test

lint:
	uv run ruff check backend
	cd frontend && npm run build

clean:
	docker compose down -v
