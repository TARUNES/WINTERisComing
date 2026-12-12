# ShopFloor Voice - convenience targets. On Windows use .\tasks.ps1 <target>.

VENV=.venv
PY=$(VENV)/bin/python
ifeq ($(OS),Windows_NT)
	PY=$(VENV)/Scripts/python.exe
endif

.PHONY: install run test lint eval smoke live-check docker reset ci

install:
	python -m venv $(VENV)
	$(PY) -m pip install -r requirements.txt

run:
	$(PY) -m uvicorn app.main:app --reload

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check app tests scripts

eval:
	$(PY) -m app.eval --by-language --out var/eval.json

smoke:
	$(PY) scripts/live_smoke.py

live-check:
	$(PY) scripts/live_call_check.py --lang ta

docker:
	docker compose up --build

reset:
	rm -f shopfloor.db var/shopfloor.db

manuals:
	$(PY) -m app.manuals fetch
	$(PY) -m app.manuals check

ci: lint test eval
