.PHONY: up down test logs

up:
	docker compose up --build -d app

down:
	docker compose down

test:
	docker compose --profile test run --rm test

logs:
	docker compose logs -f app
