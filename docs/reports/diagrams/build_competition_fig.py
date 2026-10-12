"""Dựng hình 5 — kiến trúc pipeline UIT-DSC 2026 (union pool + rerank) cho báo cáo GVHD.

Nguồn số liệu (đối chiếu code, không phóng tác):
  - Dây chuyền: ~/coding/UIT-DSC-2026/scripts/build_submission_task1_union_rerank.py (docstring)
    - Leg 1: BM25 100 văn bản + dense 100 văn bản -> RRF k=60 -> hybrid_100
    - Union pool: dedup(C_bm25_100 ∪ C_dense_100) theo chunk_id
    - Leg 2: chấm mọi cặp (câu, đoạn) bằng Vietnamese_Reranker -> second-max (alpha=0,10)
    - RRF đối xứng (w=1,0/1,0, k=60) giữa rr_union_100 và hybrid_100; hậu xử lý cache NFC
  - Số đo: results/PRIVATE-TEST-CHAMPION/TEST-016_private_verdict.json
    (2.080 câu, 350.871 cặp, 128,2 phút, pool mean 168,69 / min 115 / max 200, dense thêm 68,69)
  - Fine-tune: docs/tasks/M5-13_aitemvn_reranker_finetune.md (RUN 2: lr 1e-5, lưu ở bước 4500)
  - Chấm điểm: LEADER_BOARD.md + report §5.4 (validation 1.399 câu 0.9509 · public 0.9440/0.2036 · private 0.9353)

Chạy:  python3 docs/reports/diagrams/build_competition_fig.py
"""
import json, pathlib

CHAR = 0.604     # bề rộng 1 ký tự / 1 đơn vị font mono (fontFamily 3, đo thực tế)
LH   = 1.25
_seed = [1000]

def _s():
    _seed[0] += 1
    return _seed[0]

def T(id, x, y, size, color, text, align='left', valign='top', container=None):
    lines = text.split('\n')
    w = max(len(l) for l in lines) * CHAR * size
    h = len(lines) * size * LH
    if container:
        cw, ch = container
        w, h = cw - 24, ch - 24
    return {"type": "text", "id": id, "x": x, "y": y, "width": w, "height": h,
            "text": text, "originalText": text, "fontSize": size, "fontFamily": 3,
            "textAlign": align, "verticalAlign": valign,
            "strokeColor": color, "backgroundColor": "transparent",
            "fillStyle": "solid", "strokeWidth": 1, "strokeStyle": "solid",
            "roughness": 0, "opacity": 100, "angle": 0,
            "seed": _s(), "version": 1, "versionNonce": _s(),
            "isDeleted": False, "groupIds": [], "boundElements": None,
            "link": None, "locked": False, "containerId": None, "lineHeight": LH}

def RECT(id, x, y, w, h, fill, stroke, dashed=False, text_id=None):
    return {"type": "rectangle", "id": id, "x": x, "y": y, "width": w, "height": h,
            "strokeColor": stroke, "backgroundColor": fill, "fillStyle": "solid",
            "strokeWidth": 2, "strokeStyle": "dashed" if dashed else "solid",
            "roughness": 0, "opacity": 100, "angle": 0,
            "seed": _s(), "version": 1, "versionNonce": _s(),
            "isDeleted": False, "groupIds": [],
            "boundElements": [{"id": text_id, "type": "text"}] if text_id else None,
            "link": None, "locked": False, "roundness": {"type": 3}}

def OVAL(id, x, y, w, h, fill, stroke, dashed=False, text_id=None):
    e = RECT(id, x, y, w, h, fill, stroke, dashed, text_id)
    e["type"] = "ellipse"
    e["roundness"] = None
    return e

def LINE(id, x, y, dx, dy, color, w=2):
    return {"type": "line", "id": id, "x": x, "y": y, "width": abs(dx), "height": abs(dy),
            "strokeColor": color, "backgroundColor": "transparent", "fillStyle": "solid",
            "strokeWidth": w, "strokeStyle": "solid", "roughness": 0, "opacity": 100,
            "angle": 0, "seed": _s(), "version": 1, "versionNonce": _s(),
            "isDeleted": False, "groupIds": [], "boundElements": None,
            "link": None, "locked": False, "points": [[0, 0], [dx, dy]]}

def ARROW(id, x1, y1, x2, y2, color):
    return {"type": "arrow", "id": id, "x": x1, "y": y1,
            "width": abs(x2 - x1), "height": abs(y2 - y1),
            "strokeColor": color, "backgroundColor": "transparent", "fillStyle": "solid",
            "strokeWidth": 2, "strokeStyle": "solid", "roughness": 0, "opacity": 100,
            "angle": 0, "seed": _s(), "version": 1, "versionNonce": _s(),
            "isDeleted": False, "groupIds": [], "boundElements": None,
            "link": None, "locked": False, "points": [[0, 0], [x2 - x1, y2 - y1]],
            "startBinding": None, "endBinding": None,
            "startArrowhead": None, "endArrowhead": "arrow"}

def box(id, x, y, w, h, fill, stroke, text, size=24, color="#374151"):
    tid = id + "_t"
    return [RECT(id, x, y, w, h, fill, stroke, False, tid),
            T(tid, x + 12, y + 12, size, color, text, align='center',
              valign='middle', container=(w, h))]

def write(path, elements):
    xs = [e["x"] for e in elements]
    ys = [e["y"] for e in elements]
    xe = [e["x"] + abs(e.get("width") or 0) for e in elements]
    ye = [e["y"] + abs(e.get("height") or 0) for e in elements]
    print(f"{pathlib.Path(path).name}: {len(elements)} phần tử | "
          f"{max(xe)-min(xs):.0f} x {max(ye)-min(ys):.0f} đơn vị")
    json.dump({"type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
               "elements": elements,
               "appState": {"viewBackgroundColor": "#ffffff", "gridSize": 20},
               "files": {}},
              open(path, "w"), ensure_ascii=False, indent=2)

TITLE_C, SUB_C, SEC_C, DET_C, CODE_C = "#1e40af", "#64748b", "#1e40af", "#64748b", "#374151"
CHIP_F, CHIP_S = "#f1f5f9", "#64748b"
FLOW = "#1e3a5f"
NEUTRAL = ("#dbeafe", "#1e3a5f")     # khối xử lý chung
POOL    = ("#a7f3d0", "#047857")     # union pool
RERANK  = ("#ddd6fe", "#6d28d9")     # cross-encoder + second-max
POST    = ("#fef3c7", "#b45309")     # hậu xử lý cuộc thi
END     = ("#a7f3d0", "#047857")

e = []
e.append(T("title", 0, 0, 56, TITLE_C, "Kiến trúc pipeline đạt kết quả UIT-DSC 2026"))
e.append(T("subtitle", 0, 80, 34, SUB_C,
           "Tinh chỉnh cross-encoder · Union Candidate Pool · Second-Max Aggregation · RRF k = 60"))

# 1. corpus
e += box("corpus", 540, 170, 960, 90, *NEUTRAL,
         "327.840 đoạn văn bản (đã dedup)\nchia đoạn 256 từ, overlap 32 từ")

# 2. hai retriever
e.append(ARROW("c_l", 940, 260, 600, 330, FLOW))
e.append(ARROW("c_r", 1040, 260, 1440, 330, FLOW))
e += box("bm25", 300, 330, 600, 100, *NEUTRAL, "BM25 (từ khoá)\n100 đoạn → 100 văn bản")
e += box("dense", 1140, 330, 600, 100, *NEUTRAL,
         "Vietnamese_Embedding (1024 chiều)\n100 đoạn → 100 văn bản")

# 3. bus: hai danh sách đoạn, rồi tách thành hai đường
e.append(LINE("bus", 600, 480, 840, 0, FLOW, 3))
e.append(LINE("stub_l", 600, 430, 0, 50, FLOW))
e.append(LINE("stub_r", 1440, 430, 0, 50, FLOW))
e.append(ARROW("drop_l", 600, 480, 600, 530, FLOW))
e.append(ARROW("drop_r", 1440, 480, 1440, 530, FLOW))

# 4. đường trái: hợp nhất RRF -> hybrid 100 (đi thẳng tới bước cuối)
e += box("leg1", 300, 530, 600, 120, *NEUTRAL,
         "Đường 1 — hợp nhất bằng RRF (k = 60)\ntrên hai bảng xếp hạng văn bản\n→ danh sách hybrid 100")

# 5. đường phải: union pool -> rerank -> second-max
e += box("pool", 990, 530, 900, 130, *POOL,
         "Union Candidate Pool\ngộp hai danh sách đoạn, dedup theo mã đoạn\n"
         "≈ 168,7 đoạn/câu · min 115 · max 200 · dense thêm 68,7")
e.append(ARROW("a_pool_rr", 1440, 660, 1440, 730, FLOW))
e += box("reranker", 1040, 730, 800, 130, *RERANK,
         "Cross-encoder Vietnamese_Reranker (568M)\ntính điểm mọi cặp câu–đoạn trong pool: 350.871 cặp\n"
         "fine-tune: learning rate 1e-5, lưu ở bước 4500")
e.append(ARROW("a_rr_sm", 1440, 860, 1440, 900, FLOW))
e += box("secondmax", 1040, 900, 800, 130, *RERANK,
         "Second-Max Aggregation\nđiểm văn bản = max + α × second-max\n"
         "α = 0,10 (đồng thời xuất α = 0,0 và 0,15)")

# 6. đường trái đi thẳng xuống (không qua rerank) + nhãn
e.append(ARROW("a_bypass", 600, 650, 600, 1130, FLOW))
e.append(T("bypass_lab", 630, 850, 24, DET_C, "danh sách hybrid 100\nđi thẳng tới bước cuối"))

# 7. hội tụ: RRF đối xứng
e.append(ARROW("a_sm_fuse", 1440, 1030, 1440, 1130, FLOW))
e += box("fuse", 420, 1130, 1200, 140, *NEUTRAL,
         "RRF đối xứng (k = 60) — gộp hai đường\n"
         "danh sách hybrid 100 (đường trái) và kết quả sau second-max (đường phải)")

# 8. hậu xử lý + đầu ra
e.append(ARROW("a_fuse_post", 1020, 1270, 1020, 1330, FLOW))
e += box("post", 420, 1330, 1200, 140, *POST,
         "Hậu xử lý khi nộp bài (chỉ dùng trong cuộc thi)\n"
         "overlap cache: câu hỏi đã gặp, khớp nguyên văn (NFC) → đẩy văn bản đích lên hạng 1\n"
         "đệm đủ 5 văn bản bằng bản sao của cùng một văn bản")
e.append(ARROW("a_post_end", 1020, 1470, 1020, 1530, FLOW))
e.append(OVAL("out", 520, 1530, 1000, 88, *END, False, "out_t"))
e.append(T("out_t", 520, 1548, 24, "#374151", "Bản nộp bài — 5 văn bản cho mỗi câu hỏi",
           align='center', valign='middle', container=(1000, 60)))

# 9. dải bằng chứng
e.append(T("ev_title", 0, 1690, 38, SEC_C, "Bằng chứng đo được trên lần chạy private test"))
rows_a = ["chạy private test: 2.080 câu hỏi · 350.871 cặp câu–đoạn · 128,2 phút trên GPU T4 (Kaggle)",
          "cấu hình: RRF k = 60 · α = 0,10 · rerank max_len 1024 · pool trung bình 168,7 đoạn/câu",
          "fine-tune reranker: learning rate 1e-5, lưu ở bước 4500"]
rows_b = ["kết quả:",
          "validation nội bộ (1.399 câu) · Recall@5 0.9509",
          "public 0.9440 / 0.2036 · private 0.9353"]
for cid, x, rows in (("ev_a", 60, rows_a), ("ev_b", 1020, rows_b)):
    w = int(max(len(r) for r in rows) * CHAR * 16) + 24
    e.append(RECT(cid, x, 1750, w, 96, CHIP_F, CHIP_S, False, cid + "_t"))
    e.append(T(cid + "_t", x + 12, 1762, 16, CODE_C, "\n".join(rows), align='left',
               valign='top', container=(w, 96)))
write("docs/reports/diagrams/competition-pipeline.excalidraw", e)
