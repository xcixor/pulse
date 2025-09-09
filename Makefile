run:
	uvicorn app.main:app --reload --port 8000

test:
	pytest -q

freeze:
	pip freeze > requirements.lock

migrate:
	uv run alembic upgrade head

revision:
	uv run alembic revision --autogenerate -m "$(msg)"
