---
status: accepted
date: 2026-10-05
---

# Stack: FastAPI + React + PostgreSQL + Qdrant; model chạy in-process

Backend FastAPI chạy in-process cả BM25, embedding (AITeamVN/Vietnamese_Embedding) và reranker (AITeamVN/Vietnamese_Reranker). Frontend React (Vite) được build tĩnh và serve bằng nginx. PostgreSQL đảm nhận cả app DB (tài khoản, hội thoại, tin nhắn, feedback, trace) lẫn corpus có cấu trúc (văn bản, provision, quan hệ). Qdrant giữ một collection vector cho các chunk. Dùng một Postgres cho cả hai vai thì chỉ có một chỗ để backup và có thể join hội thoại với provision. Chạy model in-process thì bớt được một service cho bản tự host.

## Considered Options

- **Next.js** (như TRAFFIC_LAW_LLM_RAG_AGENTIC): bị loại, vì chatbot không cần SSR. (Lý do phụ ban đầu là tái dùng được stack React của VinaLawRAG và Agentic-RAG-Traffic-Law; từ 05/10/2026 các repo này chỉ để tham khảo, không port code.)
- **Redis cho bộ nhớ hội thoại**: bị loại, vì lịch sử đã nằm trong Postgres.
- **Elasticsearch / Postgres FTS cho truy hồi theo từ khóa**: bị loại, vì Postgres không có từ điển tiếng Việt và Elasticsearch thêm một cluster không cần thiết.

## Consequences

- Mỗi request có hàng đợi stream SSE riêng (Agentic-RAG-Traffic-Law từng có lỗi dùng hàng đợi global, làm lẫn token giữa các request đồng thời).
- Truy cập model trên GPU được tuần tự hoá qua một hàng đợi.
- Backend chạy đúng một worker, để mỗi model chỉ nạp vào VRAM một lần.
- **Addendum 16/10/2026 (stack frontend, chủ dự án chốt):** React + Vite + TypeScript + Tailwind CSS + Vitest, build tĩnh và
  serve bằng Nginx. Tailwind ghim **3.4** để chép thẳng class và token (`shell.css`) từ mockup `docs/mockup/src/` (mockup
  dùng Tailwind 3.4.16). Package manager là npm (commit `package-lock.json`). SSE gọi bằng `fetch` + ReadableStream vì
  endpoint chat là POST (`EventSource` chỉ hỗ trợ GET); không thêm thư viện SSE.
