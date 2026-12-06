.PHONY: build up check test down
build:
	docker compose build backend
up:
	docker compose up -d
check:
	docker compose run --rm backend python manage.py check
test:
	docker compose --profile test up -d --wait testdb
	docker compose run --rm --no-deps -e DB_HOST=testdb -e DB_NAME=test_craft3d -e DB_PASSWORD=demo backend python -m pytest --reuse-db
down:
	docker compose down
