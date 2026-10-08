@AGENTS.md

## Subagent (riêng Claude Code)

- Khi spawn subagent bằng công cụ `Agent`: chỉ dùng `model: "haiku"` (Claude Haiku 5.5) kèm `effort: "high"`. Không dùng model hay mức effort nào khác.
- Không dùng `subagent_type: "fork"`: fork luôn chạy trên model của phiên chính và bỏ qua `model`/`effort`. Dùng subagent mới (`general-purpose`, `Explore`, `Plan`…).
- Quy tắc này áp dụng cả khi một skill (`code-review`, `grilling`, `research`…) yêu cầu spawn subagent.
