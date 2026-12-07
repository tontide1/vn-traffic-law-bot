# Hệ thống một origin (vé p8/05). `make help` để xem các lệnh.
#
# `COMPOSE_FILE` cho phép chạy song song một stack khác (worktree/CI) bằng file override,
# ví dụ: `COMPOSE_FILE=docker-compose.yml:compose.wt05.yml make up`.
COMPOSE ?= docker compose
ORIGIN ?= http://127.0.0.1:8080
PREFLIGHT_ARGS ?=
PREFLIGHT_ORIGIN ?= http://web

.PHONY: help up bootstrap smoke preflight backup restore-check down logs tunnel seed-admin check-env

help: ## danh sách lệnh
	@grep -hE '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/' | column -t -s "$$(printf '\t')"

check-env:
	@test -f .env || { \
		echo "thiếu .env: cp .env.example .env rồi điền (xem deploy/README.md)" >&2; \
		exit 1; }
	@for required in GUEST_IP_SECRET LLM_MODEL; do \
		grep -qE "^$$required=.+" .env || { \
			echo "thiếu $$required trong .env — app không khởi động (xem .env.example)" >&2; \
			exit 1; }; \
	done
	@if ! grep -qE '^SETTINGS_KEY=.+' .env; then \
		echo "CẢNH BÁO: SETTINGS_KEY trống — tab Cấu hình của admin sẽ trả 503 khi Lưu." >&2; \
	fi

up: check-env ## build image + dựng postgres/qdrant → bootstrap → api/web/web-admin
	$(COMPOSE) build
	$(COMPOSE) up -d --wait postgres qdrant
	$(COMPOSE) run --rm bootstrap
	$(COMPOSE) up -d --wait api web web-admin
	@echo "web: $(ORIGIN)  ·  admin: $(ORIGIN)/admin/  ·  health: $(ORIGIN)/api/health"

bootstrap: check-env ## migrate → corpus PG → Qdrant (chỉ khi lệch mã/điểm) → seed admin
	$(COMPOSE) run --rm bootstrap

smoke: ## health + một lượt SSE qua nginx (fail nếu stream bị buffer)
	SMOKE_ORIGIN=$(ORIGIN) ./deploy/smoke.sh

preflight: check-env ## preflight trước demo (health, corpus, khoá, credit, ngân sách, 1 lượt SSE)
	@expected=$$(uv run --no-sync python -c 'from traffic_law_chatbot.corpus import build; from traffic_law_chatbot.retrieval.chunk_file import CHUNKS_FILENAME, read_chunks; print(read_chunks(build.COMMITTED / CHUNKS_FILENAME)[1])'); \
	$(COMPOSE) exec -T api python - --origin "$(PREFLIGHT_ORIGIN)" \
		--expected-corpus "$$expected" $(PREFLIGHT_ARGS) < scripts/preflight_demo.py

backup: ## pg_dump + snapshot Qdrant vào backups/ (giữ 7 bản)
	./deploy/backup.sh

restore-check: ## diễn tập khôi phục bản backup mới nhất vào DB/collection tạm
	./deploy/restore_check.sh

down: ## tắt hệ thống (giữ volume dữ liệu)
	$(COMPOSE) down

logs: ## theo dõi log của mọi service
	$(COMPOSE) logs -f --tail=100

tunnel: ## named tunnel (cần .env.tunnel; chạy SAU khi `make up` xanh)
	@test -f .env.tunnel || { \
		echo "thiếu .env.tunnel: cp .env.tunnel.example .env.tunnel rồi điền TUNNEL_TOKEN" >&2; \
		exit 1; }
	$(COMPOSE) up -d tunnel

seed-admin: check-env ## đặt lại mật khẩu admin (reset có chủ đích; bootstrap chỉ tạo mới)
	@admin_email=$$(grep -E '^ADMIN_EMAIL=.+' .env | cut -d= -f2-); \
	test -n "$$admin_email" || { echo "thiếu ADMIN_EMAIL trong .env" >&2; exit 1; }; \
	$(COMPOSE) run --rm --entrypoint python bootstrap scripts/seed_admin.py \
		--email "$$admin_email"
