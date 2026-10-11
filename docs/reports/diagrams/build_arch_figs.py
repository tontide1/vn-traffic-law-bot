"""Dựng 2 hình System Architecture cho báo cáo GVHD (one-off, cùng style build_figs.py).

Chạy:  python3 docs/reports/diagrams/build_arch_figs.py
Render: cd ~/.agents/skills/excalidraw-diagram/references && \\
        uv run python render_excalidraw.py <file.excalidraw>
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

# trạng thái: (fill, stroke, dashed)
ST = {"done":  ("#a7f3d0", "#047857", False),   # đã có
      "wip":   ("#fef3c7", "#b45309", False),   # đang dựng
      "plan":  ("#dbeafe", "#1e40af", False),   # thiết kế xong
      "todo":  ("#f1f5f9", "#64748b", True)}    # chưa dựng / chưa bắt đầu

def step(id, x, y, w, h, name, status):
    """Khối bước: tên (2 dòng tối đa) + dòng trạng thái màu ở dưới."""
    fill, stroke, dashed = ST[status]
    tid, sid = id + "_t", id + "_st"
    return [RECT(id, x, y, w, h, fill, stroke, dashed, tid),
            T(tid, x + 12, y + 16, 24, "#374151", name, align='center',
              valign='top', container=(w, h)),
            T(sid, x, y + h - 40, 24, stroke, status_label[status], align='center',
              container=(w, 40))]

status_label = {"done": "đã có", "wip": "đang dựng",
                "plan": "thiết kế xong", "todo": "chưa bắt đầu"}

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

TITLE_C, SUB_C, SEC_C, LAB_C, DET_C, CODE_C = "#1e40af", "#64748b", "#1e40af", "#3b82f6", "#64748b", "#374151"
CHIP_F, CHIP_S = "#f1f5f9", "#64748b"
FLOW = "#1e3a5f"

# ─────────────────── HÌNH 3: luồng xử lý từ câu hỏi tới câu trả lời ───────────────────
e = []
e.append(T("title", 0, 0, 56, TITLE_C, "System Architecture — luồng xử lý từ câu hỏi tới câu trả lời"))
e.append(T("subtitle", 0, 80, 34, SUB_C,
           "Màu từng bước thể hiện trạng thái: đã có · đang dựng · thiết kế xong · chưa bắt đầu"))

CX = 1000          # trục dọc tại đây
W = 700            # bề rộng khối bước
X0 = CX - W // 2

e.append(OVAL("start", CX - 300, 190, 600, 80, "#fed7aa", "#c2410c", False, "start_t"))
e.append(T("start_t", CX - 300, 220, 24, "#374151", "Câu hỏi người dùng", align='center',
           container=(600, 40)))
e.append(ARROW("a0", CX, 270, CX, 308, FLOW))

e += step("s1", X0, 310, W, 116, "Normalize query:\nviết tắt / từ đời thường → cụm luật có nguồn", "todo")
e.append(ARROW("a1", CX, 426, CX, 464, FLOW))
e += step("s2", X0, 466, W, 116, "Tra theo địa chỉ pháp lý:\n\"Điều 5 NĐ 168/2024\" → đúng điều khoản", "done")

# toả nhánh: BM25 (trái) | dense (phải)
BW = 460
e.append(ARROW("a2l", CX, 582, 480, 638, FLOW))
e.append(ARROW("a2r", CX, 582, 1520, 638, FLOW))
e += step("s3l", 250, 640, BW, 116, "Retrieval từ khoá (BM25)\nbigram · áp trạng thái hiệu lực", "done")
e += step("s3r", 1290, 640, BW, 116, "Retrieval ngữ nghĩa\nvector 1024 chiều", "done")

# hội tụ: RRF
e.append(ARROW("a3l", 480, 756, CX - 100, 808, FLOW))
e.append(ARROW("a3r", 1520, 756, CX + 100, 808, FLOW))
e += step("s4", X0, 810, W, 92, "Hợp nhất hai nhánh bằng RRF", "done")

e.append(ARROW("a4", CX, 902, CX, 938, FLOW))
e += step("s5", X0, 940, W, 116, "Rerank bằng cross-encoder\ntrên từng đoạn · ngân sách 10–20 đoạn", "wip")
e.append(ARROW("a5", CX, 1056, CX, 1092, FLOW))
e += step("s6", X0, 1094, W, 116, "Bước cấu trúc: mở rộng tham chiếu chéo\nghi chú theo hiệu lực", "plan")
e.append(ARROW("a6", CX, 1210, CX, 1246, FLOW))
e += step("s7", X0, 1248, W, 116, "Sinh câu trả lời + kiểm tra trích dẫn\ntự kiểm trước khi gửi đi", "todo")

e.append(ARROW("a7", CX, 1364, CX, 1418, FLOW))
e.append(OVAL("end", CX - 500, 1416, 1000, 88, "#f1f5f9", "#64748b", True, "end_t"))
e.append(T("end_t", CX - 500, 1448, 24, "#374151",
           "Trả lời streaming (SSE) → giao diện web · panel trích dẫn", align='center',
           container=(1000, 40)))

# chú giải trạng thái
e.append(T("lg_title", 0, 1550, 38, SEC_C, "Chú giải trạng thái"))
for i, k in enumerate(["done", "wip", "plan", "todo"]):
    fill, stroke, dashed = ST[k]
    x = i * 470
    e.append(RECT(f"lg{i}", x, 1615, 60, 40, fill, stroke, dashed))
    e.append(T(f"lg{i}_t", x + 76, 1620, 24, DET_C, status_label[k]))
write("docs/reports/diagrams/system-architecture-1-luong.excalidraw", e)

# ─────────────────── HÌNH 4: hạ tầng & công nghệ ───────────────────
e = []
e.append(T("title", 0, 0, 56, TITLE_C, "System Architecture — hạ tầng & công nghệ"))

LX, LW = 165, 1670     # cột trái / bề rộng khối tầng

e.append(T("sec_a", 0, 90, 38, SEC_C, "Tầng giao diện & API"))
e += step("t1", LX, 160, LW, 100, "FastAPI + React — trả lời streaming (SSE), panel trích dẫn nguyên văn", "todo")
e.append(ARROW("fa", LX + LW // 2, 260, LX + LW // 2, 358, FLOW))

e.append(T("sec_b", 0, 370, 38, SEC_C, "Tầng retrieval & mô hình"))
SW, GAP = 380, 50
subs = [("truy_hoi", "Retrieval từ khoá\nBM25 tự viết + bigram\náp trạng thái hiệu lực", "done"),
        ("nhung", "Vietnamese_Embedding\n(AITeamVN) · 1024 chiều\n2048 token · normalize", "done"),
        ("xep_hang", "Vietnamese_Reranker\n(AITeamVN) · 3 bản:\ngốc · cuộc thi · đồ án", "wip"),
        ("sinh", "Sinh câu trả lời\nqua LiteLLM — đã thử:\nGemini · Ollama · vLLM", "todo")]
for i, (sid, name, st) in enumerate(subs):
    e += step(sid, LX + i * (SW + GAP), 440, SW, 155, name, st)
for i in (0, 3):
    x = LX + i * (SW + GAP) + SW // 2
    e.append(ARROW(f"fb{i}", x, 595, x, 658, FLOW))

e.append(T("sec_c", 0, 670, 38, SEC_C, "Tầng lưu trữ (chạy bằng Docker)"))
STW = (LW - 60) // 2
e += step("qdrant", LX, 740, STW, 116, "Qdrant v1.19.2\ncosine · 1024 chiều · 3.190 điểm vector", "done")
e += step("pg", LX + STW + 60, 740, STW, 116, "PostgreSQL 16.15\nquan hệ · hiệu lực · 32.040 điều khoản", "done")

# dải bằng chứng: cấu hình đã đo trên GPU 6GB
e.append(T("ev_title", 0, 900, 38, SEC_C, "Cấu hình đã đo trên card 6 GB — fp16 vs fp32"))
rows = [
    f"{'fp16 · 512 token':<22}{'nạp 2 mô hình: 2174 MB':<28}{'embedding 1 câu: 236 ms':<26}rerank 12/20/50 ứng viên: 2.2 / 5.3 / 13.0 s",
    f"{'fp32 · 512 token':<22}{'nạp 2 mô hình: 4340 MB':<28}{'embedding 1 câu: 163 ms':<26}rerank 12/20/50 ứng viên: 0.45 / 1.1 / HẾT BỘ NHỚ",
]
chip_w = int(max(len(r) for r in rows) * CHAR * 16) + 24
e.append(RECT("ev_chip", 0, 970, chip_w, 84, CHIP_F, CHIP_S, False, "ev_t"))
e.append(T("ev_t", 12, 982, 16, CODE_C, "\n".join(rows), align='left', valign='top',
           container=(chip_w, 84)))
write("docs/reports/diagrams/system-architecture-2-ha-tang.excalidraw", e)
