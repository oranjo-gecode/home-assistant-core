IMAGE ?= home-assistant-dev:local
BUILD_FROM ?= ghcr.io/home-assistant/home-assistant:stable

.PHONY: help build up down logs restart shell

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

build: ## Build the dev image (IMAGE=home-assistant-dev:local)
	docker build --build-arg BUILD_FROM=$(BUILD_FROM) -t $(IMAGE) .

up: ## Start Home Assistant using the dev image
	HA_DEV_IMAGE=$(IMAGE) docker compose -f docker-compose.dev.yml up -d

down: ## Stop Home Assistant
	docker compose -f docker-compose.dev.yml down

logs: ## Tail Home Assistant logs
	docker compose -f docker-compose.dev.yml logs -f homeassistant

restart: ## Rebuild and restart
	$(MAKE) build && $(MAKE) down && $(MAKE) up

shell: ## Open a shell inside the running container
	docker exec -it homeassistant-dev bash
