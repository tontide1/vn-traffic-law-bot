# Nguồn số cho báo cáo tiến độ 10/11/2026

Tệp nội bộ — **không in vào PDF, không đọc trong video**. Mỗi dòng là một con số xuất hiện trong
`main.tex` hoặc trong lời bình video, kèm đường dẫn và dòng để tra ngược. Khi sửa một con số trong
báo cáo, sửa ở đây trước rồi mới sửa `main.tex`.

## Dữ liệu (mục 2)

- 50 văn bản · 32.040 điều khoản · 4.947 quan hệ · 3.190 đoạn trích · mã corpus `2026-10-08@bfc575b04422`
  — `docs/corpus/artifacts/documents.jsonl`, `provisions.jsonl`, `relations.jsonl`, `chunks.jsonl`
  (đếm bằng `wc -l`).
- 28/50 văn bản đã đánh chỉ mục — `docs/reports/AGENTS.md:70`.
- Véc-tơ 1024 chiều; PostgreSQL 16.15; Qdrant 1.19.2 — `docker compose` đang chạy; `src/traffic_law_chatbot/retrieval/dense.py`.

## RQ1 (mục 4, Bảng 1)

- `b2` gold 95: R@10 0,7000 · MRR 0,5362 — `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:120`.
- `b2s1`: R@10 0,8053 · MRR 0,6587 — cùng bảng, dòng `S1`.
- `b2s1s3a`: R@10 0,8000 · MRR 0,3797 — cùng bảng, dòng `S1+S3a`.
- ΔMRR −0,1565, p=0,004 — cùng bảng, cột Δ; ΔR@10 +0,1053 (S1 so b2) p=0,000.
- Nhóm 12 câu nêu địa chỉ: R@5 1,0000 với `b2s1` — cùng tệp, bảng "Tầng mà mỗi bước nhắm tới",
  dòng `S1/*`.

## RQ2 (mục 4, Bảng 2)

- dev 255: 10 ứng viên R@10 0,4765 · $0,19/1.000 câu; 20 ứng viên 0,5353 · $0,37; 35 ứng viên 0,5373 ·
  $0,61 — `.scratch/p6-measurement/issues/07-rq2-rj-row.md:228-233`.
- Δ giữa pool 10 và 20: −0,0588 [−0,0941; −0,0235], p=0,002 — cùng tệp, bảng Δ.
- Δ giữa pool 35 và 20: +0,0020, p=0,908 (trong nhiễu) — cùng bảng.
- Cấu hình đang dùng (`rjs3a`) dev 255: R@10 0,7314 · 762,7 ms p50 bước xếp lại · $0,374/1.000 câu ·
  hạ cấp 0/255 — `docs/adr/0030-jev-default-on-and-rerank-replacement.md:25`.
- Cấu hình cũ `b2s1s3a` dev 255: R@10 0,7020 — cùng ADR, bảng trên (hàng mốc), p=0,016 cho ΔR@10.
- gold 95: 0,8825 (`rjs3a`) so 0,8000 (`b2s1s3a`), MRR 0,4630 so 0,3797, p=0,000 — cùng ADR,
  `docs/adr/0030-…md:27` và `:29-52`.
- Xếp lại cục bộ cũ p50 11 147 ms — `.scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:44`.

## RQ3 (mục 4, Bảng 3)

- `g0`: số đúng 0,610 · ngoài đoạn trích 0,025 · p50 11,3 s — `.scratch/p4-answer-product/gold-100/RESULTS.md:26`.
- `g1`: số đúng 0,583 · ngoài đoạn trích 0,000 · p50 11,7 s — cùng tệp `:27`.
- Δ số đúng +0,0229 [−0,0044; +0,0618], p=0,132, 32 câu ghép cặp — cùng tệp `:36`.
- Nhóm câu có số: 0,684 → 0,710 — cùng tệp `:33-34`.

## RQ4 (mục 4, Bảng 4)

- dev 255: A0 R@10 0,4667 · A1 0,5216 (+0,0549 [+0,0216; +0,0922], p=0,000) · A3 0,6216
  (+0,1549 [+0,1039; +0,2118], p=0,000) — `.scratch/p6-measurement/issues/04-dev-ablation-5-arms.md:263-267`.
- gold 95: A3 ΔR@10 +0,0632 [−0,0246; +0,1421], p=0,158 — `.scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:92`.
- equal-token ~2.000: Δ ≈ 0 (A3 −0,0140 [−0,0930; +0,0632], p=0,786) — cùng tệp `:118`.
- `money_kept` A2 603/607 — `.scratch/p6-measurement/issues/04-dev-ablation-5-arms.md:284`.

## Tiến độ (mục 5) và kỹ thuật (mục 3)

- **Bản nộp 10/11:** 83 đầu việc = 69 `done` + 3 `wontfix` + 11 mở ⇒ **72/83 đóng** — `ls .scratch/*/issues/*.md | wc -l` và
  `grep -lE '^\*\*Status:\*\* ?(done|wontfix)' .scratch/*/issues/*.md | wc -l`.
- **Hiện tại 13/11:** 84 = 74 `done` + 3 `wontfix` (77 đóng) + 7 mở (5 `ready-for-agent`, 2 `ready-for-human`) ⇒ **77/84**.
- **Bản nộp 10/11:** 1.073 test. **Hiện tại 13/11:** **1.075** test — `uv run --extra dev pytest --collect-only -q`.
- 760 ms mỗi lượt, $0,37/1.000 câu, 20 ứng viên — `docs/adr/0030-jev-default-on-and-rerank-replacement.md:25`.
- Hạ cấp 0/255 và 0/95 — cùng ADR.
- Baseline cuộc thi UIT-DSC 2026: Recall 0,9440 public, hạng 8 — `docs/reports/weekly-2026-10-10/weekly-2026-10-10.md:119`.
- Ngày đóng băng tính năng 20/11/2026 — `PLAN.md:3` + `TODO.md:1`.

## Hình

Nguồn và cách dựng lại (09/11/2026): bốn tệp `.excalidraw` ở `hinh/nguon/`, PNG cùng tên ở `hinh/`.
Lệnh: `cd ~/.agents/skills/excalidraw-diagram/references && uv run python render_excalidraw.py
<file>.excalidraw --output <hinh>/<ten>.png --scale 1`.

- H1 số 50 / 32.040 / 4.947 / 3.190 — cùng nguồn `docs/corpus/artifacts/`.
- H2 “10 đoạn trích” — `src/traffic_law_chatbot/retrieval/retriever.py:73` (N = 10, ADR-0018);
  Jev xếp lại đang bật — `docs/adr/0030-…md:25`; DeepSeek V4.1 Flash — `.env.example:12`
  (`LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`) + thinking `low` (ADR-0022 addendum 31/10/2026);
  embedding `AITeamVN/Vietnamese_Embedding` — `src/traffic_law_chatbot/retrieval/embed_index.py`;
  ngân sách véc-tơ 1024 chiều — cùng tệp.
- H2 nhánh “Quan hệ · hiệu lực” / PostgreSQL — `docs/corpus/artifacts/relations.jsonl` + `retriever.py`.
- H3 tám giai đoạn + hai mốc 08/11 và 20/11 — `docs/reports/AGENTS.md` §7 “Mốc thời gian”.

## Chưa có nguồn (đừng dùng trong báo cáo/video)

- Số đo tỷ lệ dẫn đúng văn bản còn hiệu lực: chưa đo, bộ câu chuẩn không có nhãn hiệu lực.
- Thời gian tới chữ đầu tiên: chưa đo được (`docs` ghi `không đo được`).
- Chi phí cho bản công khai: chưa có (chưa triển khai).
