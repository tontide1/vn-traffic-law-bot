// MOCK chỉ dùng khi dev/chụp màn hình: phát lại đúng chuỗi sự kiện theo "Bảng hợp đồng sự kiện SSE" (spec P4-16).
// KHÔNG phải backend: nội dung chunk là dữ liệu minh hoạ, không dùng làm bằng chứng pháp lý.
// Chạy: npm run mock   →   API_TARGET=http://127.0.0.1:8001 npm run dev
import http from "node:http";

const PORT = Number(process.env.MOCK_PORT ?? 8001);
const DELAY = Number(process.env.MOCK_DELAY ?? 450);

const chunk = (n, over) => ({
  n, chunk_id: `168/2024/NĐ-CP:mock${n}`, dia_chi: "", noi_dung: "", doc_id: "168/2024/NĐ-CP", so_hieu: "168/2024/NĐ-CP",
  loai_van_ban: "Nghị định", nhan: "Nghị định 168/2024/NĐ-CP", dieu: null, khoan: null, diem: null, hieu_luc: "con_hieu_luc",
  ngay_hieu_luc: "2025-01-01", ghi_chu: [], ...over,
});
const NOTE = "Văn bản đã được sửa đổi, bổ sung bởi Nghị định 238/2026/NĐ-CP (hiệu lực từ 15/08/2026).";
const CHUNKS = [
  chunk(1, { dia_chi: "Điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP", dieu: "Điều 7", khoan: "Khoản 7", diem: "Điểm c", ghi_chu: [NOTE],
    noi_dung: "7. Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:\nc) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;" }),
  chunk(2, { dia_chi: "Điểm b khoản 13 Điều 7 Nghị định 168/2024/NĐ-CP", dieu: "Điều 7", khoan: "Khoản 13", diem: "Điểm b", ghi_chu: [NOTE],
    noi_dung: "13. Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:\nb) Thực hiện hành vi quy định tại điểm c khoản 7 Điều này bị trừ điểm giấy phép lái xe 04 điểm;" }),
  chunk(3, { dia_chi: "Điểm b khoản 9 Điều 6 Nghị định 168/2024/NĐ-CP", dieu: "Điều 6", khoan: "Khoản 9", diem: "Điểm b",
    noi_dung: "9. Phạt tiền từ 18.000.000 đồng đến 20.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:\nb) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;" }),
];
const OK_TEXT = "Kết luận: Người điều khiển xe máy vượt đèn đỏ bị phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng [1] và bị trừ 04 điểm giấy phép lái xe [2].\nChi tiết:\n- Hành vi “không chấp hành hiệu lệnh của đèn tín hiệu giao thông” thuộc nhóm bị phạt 4.000.000 đồng đến 6.000.000 đồng [1].\n- Nếu bạn lái ô tô, cùng hành vi này bị phạt từ 18.000.000 đồng đến 20.000.000 đồng [3].\n- Thử chèn HTML: <img src=x onerror=alert(1)> **không đậm** [9].";
const WARN_TEXT = "Kết luận: Vượt đèn đỏ bằng xe máy bị phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng [1].\nChi tiết:\n- Người vi phạm có thể bị tạm giữ phương tiện đến 07 ngày trước khi ra quyết định xử phạt [3].";
const WARN_LOI = [{ kind: "con_so_khong_khop", sentence: 2, start: WARN_TEXT.indexOf("07 ngày"), end: WARN_TEXT.indexOf("07 ngày") + 7, text: "07 ngày" }];

// Ca lỗ hổng số (chỉ để test hiển thị): 10 chunk, câu trả lời chỉ trích [5] [6] [8] ⇒ chip 1,2,4 nếu
// render theo số nội bộ. Backend thật đánh `[n]` = thứ tự chunk trong bảng bằng chứng (turn.py).
const GAP_CHUNKS = [
  chunk(1, { dia_chi: "Điều 1 Nghị định 168/2024/NĐ-CP", dieu: "Điều 1", noi_dung: "Điều 1. Phạm vi điều chỉnh..." }),
  chunk(2, { dia_chi: "Điều 2 Nghị định 168/2024/NĐ-CP", dieu: "Điều 2", noi_dung: "Điều 2. Giải thích từ ngữ..." }),
  chunk(3, { dia_chi: "Điều 3 Nghị định 168/2024/NĐ-CP", dieu: "Điều 3", noi_dung: "Điều 3. Nguyên tắc xử phạt..." }),
  chunk(4, { dia_chi: "Điều 4 Nghị định 168/2024/NĐ-CP", dieu: "Điều 4", noi_dung: "Điều 4. Thời hiệu xử phạt..." }),
  chunk(5, { dia_chi: "Điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP", dieu: "Điều 7", khoan: "Khoản 7", diem: "Điểm c",
    noi_dung: "7. Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:\nc) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;" }),
  chunk(6, { dia_chi: "Điểm b khoản 13 Điều 7 Nghị định 168/2024/NĐ-CP", dieu: "Điều 7", khoan: "Khoản 13", diem: "Điểm b",
    noi_dung: "13. Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:\nb) Thực hiện hành vi quy định tại điểm c khoản 7 Điều này bị trừ điểm giấy phép lái xe 04 điểm;" }),
  chunk(7, { dia_chi: "Điều 8 Nghị định 168/2024/NĐ-CP", dieu: "Điều 8", noi_dung: "Điều 8. Các hành vi vi phạm khác..." }),
  chunk(8, { dia_chi: "Điểm b khoản 9 Điều 6 Nghị định 168/2024/NĐ-CP", dieu: "Điều 6", khoan: "Khoản 9", diem: "Điểm b",
    noi_dung: "9. Phạt tiền từ 18.000.000 đồng đến 20.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:\nb) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;" }),
  chunk(9, { dia_chi: "Điều 9 Nghị định 168/2024/NĐ-CP", dieu: "Điều 9", noi_dung: "Điều 9. Trả hồ sơ..." }),
  chunk(10, { dia_chi: "Điều 10 Nghị định 168/2024/NĐ-CP", dieu: "Điều 10", noi_dung: "Điều 10. Hiệu lực thi hành..." }),
];
const GAP_TEXT = "Kết luận: Người điều khiển xe máy vượt đèn đỏ bị phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng [5] và bị trừ 04 điểm giấy phép lái xe [6].\nChi tiết:\n- Nếu bạn lái ô tô, cùng hành vi này bị phạt từ 18.000.000 đồng đến 20.000.000 đồng [8].";

const ev = (name, data) => ({ name, data });
const head = (degraded = false) => [
  ev("analyzing", {}), ev("retrieving", {}),
  ev("evidence", { chunks: CHUNKS, ghi_chu: [NOTE], degraded, degraded_reason: degraded ? "dense_khong_kha_dung" : null }),
  ev("generating", { lan: 1, retry: false, loi: [] }), ev("checking", { lan: 1 }),
];
const done = (status, trace_id = 101) => ev("done", { status, trace_id });

function scenario(q) {
  const s = q.toLowerCase();
  if (q.length > 500) return [ev("refusal", { text: "", status: "refusal", reason: "vuot_tran_do_dai" }), done("refusal")];
  if (s.includes("xin chào")) return [ev("answer", { text: "", status: "xa_giao", degraded: false, loi: [] }), done("xa_giao")];
  if (s.includes("giá xăng")) return [ev("analyzing", {}), ev("refusal", { text: "", status: "refusal", reason: "ngoai_pham_vi" }), done("refusal")];
  if (s.includes("ngân sách")) return [ev("refusal", { text: "", status: "budget", reason: "het_ngan_sach" }), done("budget", null)];
  if (s.includes("timeout")) return [ev("analyzing", {}), ev("retrieving", {}), ev("evidence", { chunks: CHUNKS, ghi_chu: [], degraded: false, degraded_reason: null }), ev("generating", { lan: 1, retry: false, loi: [] }),
    ev("error", { message: "Mình chưa trả lời được câu này do lỗi hệ thống. Bạn thử lại sau nhé.", reason: "timeout" }), done("error", 102)];
  if (s.includes("lỗi sinh")) return [ev("analyzing", {}), ev("retrieving", {}), ev("error", { message: "Mình chưa trả lời được câu này do lỗi hệ thống. Bạn thử lại sau nhé.", reason: "loi_truy_hoi" }), done("error", 103)];
  if (s.includes("không đạt cổng")) return [...head(), ev("refusal", { text: "", status: "refusal", reason: "khong_dat_cong" }), done("refusal", 104)];
  if (s.includes("cảnh báo")) return [...head(), ev("generating", { lan: 2, retry: true, loi: WARN_LOI }), ev("checking", { lan: 2 }),
    ev("answer", { text: WARN_TEXT, status: "answer_warning", degraded: false, loi: WARN_LOI }), done("answer_warning", 105)];
  if (s.includes("đánh số")) return [
    ev("analyzing", {}), ev("retrieving", {}),
    ev("evidence", { chunks: GAP_CHUNKS, ghi_chu: [], degraded: false, degraded_reason: null }),
    ev("generating", { lan: 1, retry: false, loi: [] }), ev("checking", { lan: 1 }),
    ev("answer", { text: GAP_TEXT, status: "answer", degraded: false, loi: [] }), done("answer", 107),
  ];
  if (s.includes("hạn chế")) return [...head(true), ev("answer", { text: OK_TEXT.split("\n").slice(0, 3).join("\n"), status: "answer", degraded: true, loi: [] }), done("answer", 106)];
  return [...head(), ev("answer", { text: OK_TEXT, status: "answer", degraded: false, loi: [] }), done("answer")];
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const json = (res, code, body) => { res.writeHead(code, { "Content-Type": "application/json" }); res.end(JSON.stringify(body)); };

http.createServer(async (req, res) => {
  let raw = "";
  for await (const c of req) raw += c;
  if (req.url === "/api/feedback") { console.log("feedback", raw); return json(res, 200, { status: "ok", feedback_id: 1 }); }
  if (req.url !== "/api/chat" || req.method !== "POST") return json(res, 404, { detail: "not found" });
  const body = JSON.parse(raw || "{}");
  console.log("chat", JSON.stringify({ question: body.question, history: (body.history ?? []).length }));
  const q = body.question ?? "";
  if (q.toLowerCase().includes("bận")) return json(res, 429, { detail: "Hệ thống đang bận", code: "he_thong_ban" });
  if (q.toLowerCase().includes("hạn mức")) return json(res, 429, { detail: "Vượt quá giới hạn câu hỏi", code: "vuot_han_muc" });
  res.writeHead(200, { "Content-Type": "text/event-stream", "Cache-Control": "no-cache" });
  const hold = q.toLowerCase().includes("chậm"); // dừng ở bước "viết" để chụp trạng thái đang chạy
  for (const { name, data } of scenario(q)) {
    res.write(`event: ${name}\ndata: ${JSON.stringify(data)}\n\n`);
    if (hold && name === "checking") return; // giữ kết nối mở
    if (name !== "done") await sleep(DELAY);
  }
  res.end();
}).listen(PORT, "127.0.0.1", () => console.log(`mock SSE ở http://127.0.0.1:${PORT}`));
