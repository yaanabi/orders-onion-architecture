COMPOSE_FILE ?= docker-compose.yml

help:
	@echo "Targets:"
	@echo "  up         	- docker compose up -d --remove-orphans"
	@echo "  build      	- docker compose build"
	@echo "  full-build 	- docker compose build --no-cache"
	@echo "  down       	- docker compose down"
	@echo "  logs       	- docker compose logs -f"
	@echo "  migrate    	- run alembic upgrade head in app container"
	@echo "  ps         	- show running services"
	@echo "  ruff-format	- ruff format-check"
	@echo "Vars:"
	@echo "  COMPOSE_FILE - docker compose file (default: docker compose.yml)"

up:
	docker compose -f $(COMPOSE_FILE) up -d --remove-orphans

build:
	docker compose -f $(COMPOSE_FILE) build

full-build:
	docker compose -f $(COMPOSE_FILE) build --no-cache

down:
	docker compose -f $(COMPOSE_FILE) down

logs:
ifdef name
	docker compose -f $(COMPOSE_FILE) logs --tail=100 -f $(name)
else
	docker compose -f $(COMPOSE_FILE) logs --tail=100 -f app
endif

migrate:
	docker compose -f $(COMPOSE_FILE) exec app alembic upgrade head

ps:
	docker compose -f $(COMPOSE_FILE) ps

ruff-format:
	docker compose -f $(COMPOSE_FILE) run --rm app bash -c 'pip install ruff && ruff check --fix --unsafe-fixes && ruff format'
