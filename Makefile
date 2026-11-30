# ShopFloor Voice - convenience targets.
# On Windows without `make`, just run the python commands shown in the README.

VENV=.venv
PY=$(VENV)/bin/python
ifeq ($(OS),Windows_NT)
	PY=$(VENV)/Scripts/python.exe
endif

.PHONY: install run test docker reset

install:
	python -m venv $(VENV)
	$(PY) -m pip install -r requirements.txt

run:
	$(PY) -m uvicorn app.main:app --reload

test:
	$(PY) -m pytest -q

docker:
	docker compose up --build

reset:
	rm -f shopfloor.db
