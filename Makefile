# Hệ thống một origin (vé p8/05). `make help` để xem các lệnh.
#
# `COMPOSE_FILE` cho phép chạy song song một stack khác (worktree/CI) bằng file override,
# ví dụ: `COMPOSE_FILE=docker-compose.yml:compose.wt05.yml make up`.
COMPOSE ?= docker compose
ORIGIN ?= http://127.0.0.1:8080

.PHONY: help up bootstrap smoke down logs check-env

help: ## danh sách lệnh
	@grep -hE '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/' | column -t -s "$$(printf '\t')"

check-env:
	@test -f .env || { \
		echo "thiếu .env: cp .env.example .env rồi điền (xem deploy/README.md)" >&2; \
		exit 1; }
	@if ! grep -qE '^SETTINGS_KEY=.+' .env; then \
		echo "CẢNH BÁO: SETTINGS_KEY trống — tab Cấu hình của admin sẽ trả 503 khi Lưu." >&2; \
	fi

up: check-env ## build image + dựng postgres/qdrant → bootstrap → api/web
	$(COMPOSE) build
	$(COMPOSE) up -d --wait postgres qdrant
	$(COMPOSE) run --rm bootstrap
	$(COMPOSE) up -d --wait api web
	@echo "web: $(ORIGIN)  ·  health: $(ORIGIN)/api/health"

bootstrap: check-env ## migrate → corpus PG → Qdrant (nếu thiếu/lệch) → seed admin
	$(COMPOSE) run --rm bootstrap

smoke: ## health + một lượt SSE qua nginx
	SMOKE_ORIGIN=$(ORIGIN) ./deploy/smoke.sh

down: ## tắt hệ thống (giữ volume dữ liệu)
	$(COMPOSE) down

logs: ## theo dõi log của mọi service
	$(COMPOSE) logs -f --tail=100
