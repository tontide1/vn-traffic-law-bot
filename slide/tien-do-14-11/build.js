// Deck slide báo cáo tiến độ 14/11/2026 — node build.js -> deck.pptx.
// Nội dung lấy từ docs/reports/tien-do-10-11/main.tex, số tra ở nguon-so.md; đặc tả hình thức ở slide/DESIGN.md.
const path = require("path");
const pptxgen = require("pptxgenjs");

const A = (f) => path.join(__dirname, "assets", f);
const OUT = path.join(__dirname, "deck.pptx");

const HEX = {
  primary: "3155B7",
  dark: "203D91",
  bg: "F7F8FA",
  text: "26344D",
  muted: "60708A",
  light: "DCE6FA",
  white: "FFFFFF",
  hair: "DCE3EF",
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };
pres.author = "Phan Tấn Tài";
pres.title = "Báo cáo tiến độ đồ án: trợ lý tra cứu luật giao thông";
pres.company = "DHKHDL18A";

const W = 13.333;
const MX = 0.75;
const CW = W - 2 * MX; // 11.833
const FOOT_Y = 6.96;
const FN = "Arial";

// ---------- Masters ----------
pres.defineSlideMaster({ title: "COVER", background: { color: HEX.bg }, objects: [] });

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.bg },
  objects: [
    { line: { x: MX, y: 1.38, w: CW, h: 0, line: { color: HEX.hair, width: 1 } } },
    { line: { x: MX, y: FOOT_Y, w: CW, h: 0, line: { color: HEX.hair, width: 1 } } },
    {
      text: {
        text: "Báo cáo tiến độ · 14/11/2026",
        options: { x: MX, y: FOOT_Y + 0.04, w: 6, h: 0.28, fontFace: FN, fontSize: 10.5, color: HEX.muted, margin: 0 },
      },
    },
  ],
  slideNumber: { x: 11.83, y: FOOT_Y + 0.04, w: 0.75, h: 0.28, fontFace: FN, fontSize: 10.5, color: HEX.muted, align: "right" },
});

// ---------- Helpers ----------
function txt(s, text, x, y, w, h, o = {}) {
  s.addText(text, { x, y, w, h, isTextBox: true, margin: 0, valign: "top", fontFace: FN, fontSize: 18, color: HEX.text, ...o });
}

function content(eyebrow, title) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  txt(s, eyebrow.toUpperCase(), MX, 0.42, CW, 0.26, { fontSize: 13, bold: true, color: HEX.muted, charSpacing: 1.6 });
  txt(s, title, MX, 0.7, CW, 0.62, { fontSize: 32, bold: true, color: HEX.dark, valign: "middle" });
  return s;
}

function rule(s, x, y, w, color = HEX.hair, width = 1) {
  s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color, width } });
}

function card(s, x, y, w, h, o = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h,
    rectRadius: o.radius === undefined ? 0.06 : o.radius,
    fill: { color: o.fill || HEX.white },
    line: { color: o.border || HEX.hair, width: o.borderWidth === undefined ? 1 : o.borderWidth },
  });
}

// Mỗi gạch đầu dòng là một run: pptxgenjs sinh một <a:pPr> cho mỗi run, nên trộn nhiều run
// trong một đoạn sẽ ra hai <a:pPr> trong cùng <a:p> — XML không hợp lệ, PowerPoint đòi sửa tệp.
function bullets(s, items, x, y, w, h, o = {}) {
  const runs = items.map((t, i) => {
    const item = typeof t === "string" ? { text: t } : t;
    return {
      text: item.text,
      options: {
        bold: item.bold,
        bullet: { indent: 18 },
        ...(i < items.length - 1 ? { breakLine: true } : {}),
        paraSpaceAfter: o.spaceAfter === undefined ? 10 : o.spaceAfter,
      },
    };
  });
  s.addText(runs, { x, y, w, h, isTextBox: true, margin: 0, valign: "top", fontFace: FN, fontSize: 19, color: HEX.text, ...o });
}

function img(s, file, x, y, w, ratio) {
  const h = w * ratio;
  s.addImage({ path: A(file), x, y, w, h });
  return h;
}

// Bảng: hàng đầu là tiêu đề cột; `align` theo cột; dòng `emphasize` là cấu hình đang dùng.
function table(s, x, y, colW, rows, o = {}) {
  const bodySize = o.fontSize || 18;
  const headSize = o.headSize || 14;
  const align = o.align || colW.map((_, ci) => (ci === 0 ? "left" : "right"));
  const data = rows.map((row, ri) => {
    const isHead = ri === 0;
    const strong = isHead || (o.emphasize || []).includes(ri);
    return row.map((cell, ci) => ({
      text: String(cell),
      options: {
        fontFace: FN,
        fontSize: isHead ? headSize : bodySize,
        bold: strong,
        color: isHead || (o.emphasize || []).includes(ri) ? HEX.dark : HEX.text,
        fill: { color: isHead ? HEX.light : HEX.white },
        align: align[ci],
        valign: "middle",
        margin: [0.05, 0.14, 0.05, 0.14],
      },
    }));
  });
  s.addTable(data, {
    x, y, colW, rowH: o.rowH || 0.52,
    border: { type: "solid", color: HEX.hair, pt: 1 },
    autoPage: false,
  });
}

function kpi(s, x, y, w, value, label, o = {}) {
  txt(s, value, x, y, w, o.vh || 0.72, { fontSize: o.vs || 40, bold: true, color: o.color || HEX.primary, valign: "middle" });
  txt(s, label, x, y + (o.vh || 0.72) + 0.04, w, o.lh || 0.5, { fontSize: o.ls || 15, color: HEX.muted });
}

function label(s, text, x, y, w) {
  txt(s, text.toUpperCase(), x, y, w, 0.24, { fontSize: 13, bold: true, color: HEX.primary, charSpacing: 1.2 });
}

function band(s, text, y, h = 0.72, o = {}) {
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: CW, h, fill: { color: o.fill || HEX.light }, line: { color: o.fill || HEX.light, width: 0 } });
  txt(s, text, MX + 0.3, y, CW - 0.6, h, { fontSize: o.fontSize || 18, color: HEX.text, valign: "middle" });
}

// ---------- Slides ----------
// 1. Bìa
{
  const s = pres.addSlide({ masterName: "COVER" });
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: 1.6, w: 0.07, h: 2.0, fill: { color: HEX.primary }, line: { color: HEX.primary, width: 0 } });
  txt(s, "BÁO CÁO TIẾN ĐỘ ĐỒ ÁN · 14/11/2026", MX + 0.3, 1.6, 9, 0.3, { fontSize: 12.5, bold: true, color: HEX.primary, charSpacing: 1.8 });
  txt(s, "Trợ lý tra cứu luật giao thông", MX + 0.3, 1.98, 11.2, 1.05, { fontSize: 46, bold: true, color: HEX.dark, valign: "middle" });
  txt(s, "Hỏi đáp tiếng Việt: trả lời ngắn, kèm trích dẫn đúng điều khoản, nói rõ khi thiếu căn cứ.", MX + 0.3, 3.14, 11.2, 0.5, {
    fontSize: 19, color: HEX.muted,
  });
  rule(s, MX, 4.7, CW, HEX.hair, 1);
  const meta = [
    ["SINH VIÊN", "Phan Tấn Tài — 22684181", "DHKHDL18A"],
    ["GIẢNG VIÊN HƯỚNG DẪN", "ThS. Trần Tấn Thành", ""],
    ["NGÀY BÁO CÁO", "14/11/2026", ""],
  ];
  meta.forEach(([k, v1, v2], i) => {
    const x = MX + i * 4.0;
    txt(s, k, x, 5.0, 3.6, 0.26, { fontSize: 12, bold: true, color: HEX.primary, charSpacing: 1.4 });
    txt(s, v1, x, 5.32, 3.7, 0.34, { fontSize: 18, bold: true, color: HEX.text });
    if (v2) txt(s, v2, x, 5.7, 3.7, 0.3, { fontSize: 16, color: HEX.muted });
  });
  s.addNotes(
    "Báo cáo tiến độ đồ án trợ lý tra cứu luật giao thông, báo cáo ngày 14/11/2026 (bản PDF nộp 10/11/2026). Deck đi theo đúng thứ tự báo cáo: bài toán và phạm vi, dữ liệu, kiến trúc, bốn câu hỏi nghiên cứu, rồi tiến độ và việc còn lại. "
    + "Nguồn: main.tex:15-19 (bìa); nội dung các slide sau lấy từ main.tex:21-260, số tra ở nguon-so.md.",
  );
}

// 2. Bài toán + phạm vi
{
  const s = content("Bài toán · Phạm vi", "Một hành vi, nhiều văn bản, nhiều cách gọi");
  txt(s, "Mỗi lần sửa luật: dễ dẫn nhầm điều khoản đã bị thay thế.", MX, 1.52, 8.6, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  bullets(s, [
    "Vượt đèn đỏ nằm rải ở luật, nghị định, thông tư, cả văn bản hợp nhất.",
    "Người hỏi dùng lời thường (“chạy quá tốc độ”, “nồng độ cồn”).",
    "Tra tay chậm và dễ dẫn nhầm điều khoản đã bị sửa.",
  ], MX, 2.06, 7.0, 2.5, { fontSize: 20, spaceAfter: 14 });

  card(s, 7.85, 2.02, 4.73, 1.98, { fill: HEX.white });
  label(s, "Sản phẩm", 8.13, 2.24, 4.2);
  bullets(s, [
    "Trả lời ngắn, kèm trích dẫn đúng điều khoản.",
    "Nói rõ khi không đủ căn cứ.",
  ], 8.13, 2.58, 4.2, 1.5, { fontSize: 18, spaceAfter: 12 });

  label(s, "Phạm vi", MX, 4.86, 3);
  band(s, "50 văn bản luật giao thông và y tế liên quan; trích dẫn đúng ngang phần trả lời.", 5.18, 1.12);
  s.addNotes(
    "Bài toán: một hành vi như vượt đèn đỏ nằm rải ở luật, nghị định, thông tư của Bộ Công an, Bộ Xây dựng, Bộ Y tế, cộng thêm văn bản hợp nhất; người hỏi lại dùng lời thường nên tra tay chậm và dễ dẫn nhầm điều khoản đã bị sửa. "
    + "Vì vậy em làm một trợ lý hỏi đáp tiếng Việt: trả lời ngắn, kèm trích dẫn đúng điều khoản, và nói rõ khi không đủ căn cứ. "
    + "Phạm vi là 50 văn bản tải từ thư viện pháp luật; câu “quan trọng ngang phần trả lời” trong báo cáo bị cụt ý, ở đây viết lại cho đủ nghĩa. "
    + "Nguồn: main.tex:24-37.",
  );
}

// 3. Bốn câu hỏi nghiên cứu
{
  const s = content("Câu hỏi nghiên cứu", "Bốn câu hỏi, mỗi câu một bước của kiến trúc");
  const rows = [
    ["RQ1", "Cấu trúc", "Nhận địa chỉ pháp lý + tra hiệu lực có tăng Recall@10?"],
    ["RQ2", "Rerank", "Bao nhiêu candidate vào rerank, và rerank bằng LLM có tốt hơn?"],
    ["RQ3", "Trích dẫn", "Kiểm trích dẫn tất định có giảm số nằm ngoài đoạn dẫn?"],
    ["RQ4", "Chunking", "Chunk theo cấu trúc điều khoản có tốt hơn chunk đều?"],
  ];
  rows.forEach(([tag, name, q], i) => {
    const y = 1.78 + i * 1.32;
    txt(s, tag, MX, y + 0.08, 1.1, 0.4, { fontSize: 16, bold: true, color: HEX.primary, charSpacing: 1.2, valign: "middle" });
    txt(s, name, MX + 1.15, y, 3.1, 0.56, { fontSize: 23, bold: true, color: HEX.dark, valign: "middle" });
    txt(s, q, MX + 4.4, y, 7.43, 0.56, { fontSize: 18, color: HEX.text, valign: "middle" });
    if (i < rows.length - 1) rule(s, MX, y + 1.14, CW, HEX.hair, 1);
  });
  s.addNotes(
    "Bốn câu hỏi nghiên cứu, mỗi câu ứng với một quyết định trong kiến trúc: RQ1 là có thêm bước nhận địa chỉ pháp lý và bước tra hiệu lực vào mặc định không; RQ2 là đưa bao nhiêu candidate vào rerank và có dùng LLM để rerank không; "
    + "RQ3 là có bắt buộc kiểm trích dẫn trước khi trả lời; RQ4 là chunking theo cấu trúc điều khoản hay cắt đều. "
    + "Nguồn: main.tex:38-50.",
  );
}

// 4. Dữ liệu
{
  const s = content("Dữ liệu", "Từ văn bản gốc tới dữ liệu retrieval");
  img(s, "h1-pipeline.png", MX, 1.62, CW, 380 / 1600); // h = 2.81
  const cols = [
    ["Index", "28 trong 50 văn bản đã index đầy đủ."],
    ["Quan hệ", "Sửa đổi — thay thế — hợp nhất, kèm hiệu lực theo ngày."],
    ["Lưu trữ", "PostgreSQL giữ quan hệ và hiệu lực; Qdrant giữ embedding 1024 chiều."],
  ];
  rule(s, MX, 4.86, CW, HEX.hair, 1);
  cols.forEach(([h, d], i) => {
    const x = MX + i * 4.0;
    txt(s, h, x, 5.02, 3.5, 0.32, { fontSize: 18, bold: true, color: HEX.dark });
    txt(s, d, x, 5.4, 3.55, 1.2, { fontSize: 17, color: HEX.text });
    if (i > 0) s.addShape(pres.shapes.LINE, { x: x - 0.32, y: 5.08, w: 0, h: 1.0, line: { color: HEX.hair, width: 1 } });
  });
  s.addNotes(
    "Kho dữ liệu gồm 50 văn bản luật giao thông và y tế liên quan, trong đó 28 văn bản đã index đầy đủ; từ đó ra 32.040 điều khoản, 4.947 quan hệ sửa đổi — thay thế — hợp nhất kèm trạng thái hiệu lực theo ngày, và 3.190 chunk để tìm kiếm. "
    + "PostgreSQL giữ quan hệ và hiệu lực, Qdrant giữ vector 1024 chiều của từng đoạn. "
    + "Nguồn: main.tex:52-65 (bốn số lấy từ Hình 1); 28/50 index theo docs/reports/AGENTS.md:70; corpus 2026-10-08 theo nguon-so.md §Dữ liệu.",
  );
}

// 5. Kiến trúc hai chặng
{
  const s = content("Kiến trúc", "Hai chặng: dựng dữ liệu một lần, trả lời mỗi lượt");
  img(s, "h2-pipeline-rag.png", MX, 1.62, 6.6, 1260 / 1600); // h = 5.2
  const x = MX + 6.6 + 0.3;
  const w = W - MX - x;
  label(s, "Nạp một lần", x, 1.66, w);
  txt(s, "Chunk → embedding 1024 chiều → Qdrant; quan hệ và hiệu lực → PostgreSQL.", x, 1.96, w, 0.9, {
    fontSize: 17, color: HEX.text,
  });
  rule(s, x, 3.02, w, HEX.hair, 1);
  label(s, "Mỗi lượt hỏi — ba bước", x, 3.14, w);
  const steps = [
    ["Đọc câu hỏi", "viết lại, tách câu ghép, nhận loại xe"],
    ["Retrieval", "BM25 ∥ dense, gộp bằng RRF, rerank 20 candidate"],
    ["Chốt", "tra cấu trúc, giữ 10 chunk, sinh câu trả lời"],
  ];
  steps.forEach(([h2, d], i) => {
    const y = 3.46 + i * 0.8;
    txt(s, h2, x, y, w, 0.3, { fontSize: 17, bold: true, color: HEX.dark });
    txt(s, d, x, y + 0.3, w, 0.44, { fontSize: 15.5, color: HEX.muted });
  });
  rule(s, x, 5.98, w, HEX.hair, 1);
  txt(s, "Hai ngưỡng: gate ở đầu lượt và kiểm trích dẫn sau khi sinh; trượt hai lần thì từ chối.", x, 6.08, w, 0.8, {
    fontSize: 16, color: HEX.text,
  });
  s.addNotes(
    "Chặng khởi tạo chạy mỗi lần nạp dữ liệu: chunking, embedding thành vector 1024 chiều vào Qdrant, còn quan hệ và trạng thái hiệu lực vào PostgreSQL. "
    + "Chặng trả lời chạy mỗi lượt hỏi, ba bước: đọc câu hỏi, tìm kiếm hai đường (BM25 cho câu nêu đúng thuật ngữ, dense cho câu văn theo lời thường) rồi gộp và rerank 20 candidate, cuối cùng tra cấu trúc để giữ 10 chunk và sinh câu trả lời. "
    + "Hai ngưỡng chặn nằm ở hai đầu: gate trước khi chạy và bước kiểm trích dẫn sau khi sinh. "
    + "Nguồn: main.tex:67-107.",
  );
}

// 6. Cổng quyết định Jev
{
  const s = content("Kiến trúc · Gate", "Gate Jev hỏi bốn câu trước khi chạy pipeline");
  txt(s, "Jev trả xác suất cho bốn câu hỏi, không sinh văn bản.", MX, 1.52, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.02, [3.5, 5.4, 2.933], [
    ["Câu hỏi của gate", "Dùng để", "Ngưỡng"],
    ["Ý định câu hỏi", "Chặn câu xã giao, ngoài phạm vi", "đang tắt"],
    ["Khớp câu dựng sẵn", "Shortcut: trả lời ngay", "≥ 0,90"],
    ["Loại phương tiện", "Điều kiện của shortcut", "trùng loại xe"],
    ["Injection", "Chặn yêu cầu sai lệch", "0,70 · 27/31"],
  ], { rowH: 0.6, fontSize: 18, align: ["left", "left", "right"], emphasize: [2] });
  txt(s, "Shortcut chỉ khi: khớp ≥ 0,90, đúng loại xe, đúng bản dữ liệu, match ≥ 0,60.", MX, 5.22, CW, 0.34, {
    fontSize: 17, color: HEX.text,
  });
  txt(s, "Trượt cả bốn thì chạy pipeline đầy đủ; Jev lỗi thì hạ cấp, vẫn trả lời.", MX, 5.66, CW, 0.4, {
    fontSize: 17, color: HEX.muted,
  });
  s.addNotes(
    "Gate dùng Jev, model chỉ trả quyết định có xác suất chứ không sinh văn bản. Bốn câu hỏi theo thứ tự: ý định câu hỏi, khớp câu trả lời dựng sẵn, loại phương tiện, tín hiệu injection. "
    + "Lớp ý định hiện đang tắt vì chưa chốt được ngưỡng phù hợp; lớp shortcut cần khớp ≥ 0,90 kèm đúng loại phương tiện, đúng bản dữ liệu và điểm khớp retrieval ≥ 0,60; lớp injection đặt ngưỡng 0,70, chặn đúng 27/31 câu dev set và không chặn câu nào trong bộ hợp lệ. "
    + "Nguồn: main.tex:80-95 (bốn lớp, 0,70, 0,90, 0,60); thứ tự và tên bốn câu hỏi theo ADR-0024.",
  );
}

// 7. Bốn mô hình, bốn việc
{
  const s = content("Kiến trúc · Model", "Bốn model, bốn vai");
  txt(s, "Mỗi model giữ một vai để đo riêng chi phí và độ trễ.", MX, 1.52, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  const rows = [
    ["DeepSeek V4.1 Flash", "Đọc câu hỏi và viết câu trả lời", "Một LLM cho cả hai vai."],
    ["Jev", "Rerank + gate quyết định", "Mặc định từ 08/11; rerank 20 candidate."],
    ["Vietnamese_Embedding", "Dense retrieval", "Tìm được điều khoản khi câu hỏi dùng lời thường."],
    ["Vietnamese_Reranker", "Cross-encoder xếp hạng", "Đối chứng RQ2; đã bỏ khỏi mặc định."],
  ];
  rows.forEach(([name, job, note], i) => {
    const y = 2.06 + i * 1.16;
    txt(s, name, MX, y, 4.6, 0.66, { fontSize: 20, bold: true, color: HEX.dark, valign: "middle" });
    txt(s, job, MX + 4.85, y, 6.98, 0.38, { fontSize: 18, color: HEX.text });
    txt(s, note, MX + 4.85, y + 0.38, 6.98, 0.4, { fontSize: 15.5, color: HEX.muted });
    if (i < rows.length - 1) rule(s, MX, y + 1.02, CW, HEX.hair, 1);
  });
  s.addNotes(
    "Bốn model, mỗi cái một việc. DeepSeek V4.1 Flash vừa đọc câu hỏi vừa viết câu trả lời, cố ý dùng một model cho cả hai vai để chi phí và độ trễ dễ đoán. "
    + "Jev rerank candidate và làm gate; nó chỉ trả quyết định có xác suất, không sinh văn bản. "
    + "Hai model của AITeamVN: Vietnamese_Embedding lo dense retrieval, Vietnamese_Reranker là cross-encoder cục bộ dùng làm đối chứng trong RQ2 và đã bị bỏ khỏi mặc định vì hơn 11 giây mỗi lượt. "
    + "Nguồn: main.tex:96-103, main.tex:179; Jev bật mặc định theo ADR-0030.",
  );
}

// 8. RQ1 — ba phương án retrieval
{
  const s = content("RQ1 · Cấu trúc", "Bước nhận địa chỉ là bước tốt nhất");
  txt(s, "Gold set 95 câu. Recall@10 = có điều khoản đúng trong 10 kết quả đầu.", MX, 1.52, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.02, [4.833, 3.5, 3.5], [
    ["Phương án", "Recall@10", "MRR"],
    ["BM25 + dense", "0,7000", "0,5362"],
    ["+ nhận địa chỉ pháp lý", "0,8053", "0,6587"],
    ["+ tra hiệu lực (đang dùng)", "0,8000", "0,3797"],
  ], { rowH: 0.6, fontSize: 18, emphasize: [3] });
  bullets(s, [
    { text: "Nhận địa chỉ: Recall@10 +0,1053; nhóm 12 câu nêu địa chỉ lên 1,0000.", bold: true },
    "Trần tầng khó: 30 câu không nêu địa chỉ — trần 0,5333, giới hạn của dữ liệu.",
  ], MX, 4.86, CW, 1.6, { fontSize: 19, spaceAfter: 14 });
  s.addNotes(
    "Ba phương án retrieval trên cùng gold set 95 câu. BM25 + dense: Recall@10 0,7000, MRR 0,5362. "
    + "Thêm bước nhận địa chỉ pháp lý lên 0,8053 và 0,6587 — đây là bước tốt nhất, chênh 0,1053, p nhỏ hơn 0,05; riêng nhóm 12 câu có nêu địa chỉ thì Recall@10 là 1,0000. "
    + "Thêm bước tra hiệu lực giữ Recall@10 ở 0,8000 nhưng kéo MRR xuống 0,3797, sang slide sau. "
    + "Nguồn: main.tex:132-150 (Bảng 1); số chi tiết ở nguon-so.md §RQ1.",
  );
}

// 9. RQ1 — giá của bước tra hiệu lực
{
  const s = content("RQ1 · Giá của bước tra hiệu lực", "Đúng văn bản còn hiệu lực, trả giá bằng MRR");
  const metric = (x, y, value, note, o = {}) => {
    txt(s, value, x, y, 2.5, 0.8, { fontSize: o.vs || 36, bold: true, color: o.color || HEX.primary, valign: "middle" });
    txt(s, note, x, y + 0.82, 2.5, 0.6, { fontSize: 14, color: HEX.muted });
  };
  const cards = [
    ["Tra hiệu lực — đang dùng", HEX.light, [["0,8000", "Recall@10", { color: HEX.dark }], ["0,3797", "MRR", {}]]],
    ["Chỉ nhận địa chỉ", HEX.white, [["0,8053", "Recall@10", { color: HEX.muted }], ["0,6587", "MRR", { color: HEX.muted }]]],
  ];
  cards.forEach(([head, fill, vals], i) => {
    const x = MX + i * 6.05, w = 5.78;
    card(s, x, 1.7, w, 2.5, { fill, border: fill === HEX.white ? HEX.hair : fill });
    label(s, head, x + 0.32, 1.92, w - 0.64);
    metric(x + 0.32, 2.42, vals[0][0], vals[0][1], { color: vals[0][2].color });
    metric(x + 3.0, 2.42, vals[1][0], vals[1][1], { color: vals[1][2].color });
  });
  bullets(s, [
    "MRR −0,1565, p = 0,004; Recall@10 gần như giữ nguyên.",
    "Bước này loại điều khoản bị thay thế, thêm điều khoản hợp nhất.",
    { text: "Vẫn bật: đúng hiệu lực quan trọng hơn thứ hạng.", bold: true },
  ], MX, 4.62, CW, 2.1, { fontSize: 19, spaceAfter: 16 });
  s.addNotes(
    "Bước tra hiệu lực giữ nguyên Recall@10 — 0,8000 so 0,8053 — nhưng làm xấu MRR: 0,3797 so 0,5362, chênh 0,1565, p = 0,004. Em vẫn chọn bật, vì đúng văn bản còn hiệu lực quan trọng hơn thứ hạng của điều khoản. "
    + "Cách làm: dùng bảng quan hệ để loại điều khoản đã bị thay thế và thêm điều khoản hợp nhất tương ứng. "
    + "Nguồn: main.tex:147-149 (ΔMRR 0,1565, p = 0,004); main.tex:126-129 (bước tra hiệu lực); bảng số ở nguon-so.md §RQ1.",
  );
}

// 10. RQ2 — hai mươi candidate
{
  const s = content("RQ2 · Rerank", "20 candidate là đủ");
  const cards = [
    ["Dev set 255 câu", "0,7020", "0,7314", "p = 0,016"],
    ["Gold set 95 câu", "0,8000", "0,8825", "p = 0,000"],
  ];
  cards.forEach(([set, before, after, p], i) => {
    const x = MX + i * 6.05, w = 5.78;
    card(s, x, 1.72, w, 2.2, { fill: HEX.white });
    label(s, set, x + 0.32, 1.92, w - 0.64);
    txt(s, before, x + 0.32, 2.28, 2.1, 0.88, { fontSize: 32, bold: true, color: HEX.muted, valign: "middle" });
    txt(s, "→", x + 2.44, 2.28, 0.42, 0.88, { fontSize: 26, color: HEX.muted, align: "center", valign: "middle" });
    txt(s, after, x + 2.9, 2.26, w - 3.2, 0.92, { fontSize: 44, bold: true, color: HEX.primary, valign: "middle" });
    txt(s, p + "  ·  Recall@10", x + 0.32, 3.32, w - 0.64, 0.34, { fontSize: 15, color: HEX.muted });
  });
  bullets(s, [
    "35 candidate: +0,0020 (nhiễu), chi phí ×1,65.",
    { text: "10 candidate: mất 0,0588 Recall@10, p < 0,05.", bold: true },
  ], MX, 4.32, CW, 1.2, { fontSize: 19, spaceAfter: 14 });
  rule(s, MX, 5.6, CW, HEX.hair, 1);
  txt(s, "Gold set tăng nhiều hơn dev set vì câu dài hơn, nêu tình huống thay vì từ khoá.", MX, 5.76, CW, 0.4, {
    fontSize: 17, color: HEX.muted,
  });
  s.addNotes(
    "Hai mươi là đủ. Trên dev set 255 câu, rerank đưa Recall@10 từ 0,7020 lên 0,7314, p = 0,016; trên gold set 95 câu từ 0,8000 lên 0,8825, p = 0,000. "
    + "Lên 35 candidate chỉ hơn 0,0020 — trong nhiễu — mà chi phí gấp 1,65 lần; xuống 10 candidate mất 0,0588, p nhỏ hơn 0,05. "
    + "Mức tăng trên gold set lớn hơn dev set vì câu dài hơn và nêu tình huống thay vì nêu từ khoá. "
    + "Nguồn: main.tex:155-177; số chi tiết ở nguon-so.md §RQ2 và ADR-0030.",
  );
}

// 11. RQ2 — giá của rerank
{
  const s = content("RQ2 · Giá của rerank", "760 ms và $0,37 cho mỗi 1.000 câu");
  kpi(s, MX, 1.86, 6.2, "760 ms", "thêm vào mỗi lượt khi rerank 20 candidate", { vs: 54, vh: 0.92 });
  rule(s, MX, 3.42, 6.2, HEX.hair, 1);
  kpi(s, MX, 3.56, 6.2, "hơn 11 giây", "nếu rerank cục bộ bằng cross-encoder — đã bỏ", { vs: 42, vh: 0.76, color: HEX.muted });
  rule(s, MX, 5.02, 6.2, HEX.hair, 1);
  txt(s, "Mỗi lượt trả lời trung vị 11,3 giây; rerank thêm 760 ms là chấp nhận được.", MX, 5.16, 6.2, 0.6, {
    fontSize: 17, color: HEX.text,
  });

  label(s, "Chi phí cho mỗi 1.000 câu", 7.35, 1.86, 5.2);
  table(s, 7.35, 2.2, [3.2, 2.03], [
    ["Candidate", "Chi phí"],
    ["10", "0,19"],
    ["20 (đang dùng)", "0,37"],
    ["35", "0,61"],
  ], { rowH: 0.6, fontSize: 18, emphasize: [2] });
  txt(s, "Chi phí tăng theo số candidate, nên mức 20 là điểm dừng có lý.", 7.35, 4.72, 5.23, 0.5, { fontSize: 17, color: HEX.muted });
  band(s, "Đổi lại: +0,0294 Recall@10 trên dev set, +0,0825 trên gold set.", 6.0, 0.72);
  s.addNotes(
    "Giá của rerank: khoảng 760 ms mỗi lượt và $0,37 cho mỗi 1.000 câu. "
    + "Chi phí theo số candidate: 10 candidate $0,19; 20 candidate $0,37; 35 candidate $0,61 cho 1.000 câu. "
    + "Cách rerank cục bộ bằng cross-encoder từng thử tốn hơn 11 giây mỗi lượt nên đã bỏ. "
    + "Nguồn: main.tex:104-105, main.tex:161-164, main.tex:175, main.tex:179; 11,3 giây theo main.tex:189.",
  );
}

// 12. RQ3 — kiểm trích dẫn
{
  const s = content("RQ3 · Trích dẫn", "Kiểm trích dẫn xoá hẳn số ngoài đoạn dẫn");
  txt(s, "Gold set 100 câu, 11 câu có con số (mức phạt, thời hạn, nồng độ).", MX, 1.52, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.02, [4.833, 3.5, 3.5], [
    ["Chế độ", "Số đúng", "Ngoài đoạn dẫn"],
    ["Không kiểm tra", "0,610", "0,025"],
    ["Có kiểm tra (đang dùng)", "0,583", "0,000"],
  ], { rowH: 0.6, fontSize: 18, emphasize: [2] });
  bullets(s, [
    "Giá: −0,027 số đúng, CI 95% chứa 0 (p = 0,132).",
    "Nhóm câu có con số: 0,684 → 0,710.",
    { text: "Vẫn bật: chặn được lỗi nguy hiểm nhất.", bold: true },
  ], MX, 4.62, CW, 2.1, { fontSize: 19, spaceAfter: 16 });
  s.addNotes(
    "Bước kiểm trích dẫn xoá hẳn số nằm ngoài đoạn dẫn: từ 0,025 xuống 0,000. Giá phải trả là 0,027 tỷ lệ số đúng, nhưng khoảng tin cậy 95% chứa 0, p = 0,132, tức chưa tách khỏi nhiễu. "
    + "Em vẫn bật mặc định vì bước này chặn đúng loại lỗi nguy hiểm nhất: trích một mức phạt không có trong điều khoản được dẫn. Ở nhóm câu có con số, tỷ lệ đúng còn nhích lên 0,684 → 0,710. "
    + "Nguồn: main.tex:183-204 (Bảng 3); Δ chi tiết ở nguon-so.md §RQ3.",
  );
}

// 13. RQ4 — chunking
{
  const s = content("RQ4 · Chunking", "Chunk theo cấu trúc hơn chunk đều 0,1549");
  txt(s, "Dev set 255 câu. Mỗi chunk là một khoản trọn vẹn, mang tiêu đề điều và số hiệu.", MX, 1.52, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.02, [4.3, 3.2, 4.333], [
    ["Cách chunk", "Recall@10", "Chênh lệch (CI 95%)"],
    ["Fixed window", "0,4667", "mốc"],
    ["Sliding window", "0,5216", "+0,0549 [+0,0216; +0,0922]"],
    ["Theo cấu trúc (đang dùng)", "0,6216", "+0,1549 [+0,1039; +0,2118]"],
  ], { rowH: 0.6, fontSize: 18, emphasize: [3] });
  bullets(s, [
    "Gold set: +0,0632, CI chứa 0 — chưa đủ lực.",
    "Equal-token ~2.000: Δ ≈ 0; ưu thế thật là tiết kiệm token.",
    "Cắt theo dòng mất 4/607 con số tiền → không chọn.",
  ], MX, 4.66, CW, 2.2, { fontSize: 19, spaceAfter: 14 });
  s.addNotes(
    "Trên dev set 255 câu, chunk theo cấu trúc điều khoản hơn fixed window 0,1549, khoảng tin cậy [+0,1039; +0,2118], p nhỏ hơn 0,05; sliding window ở giữa với +0,0549. "
    + "Trên gold set 95 câu, chênh lệch chỉ còn 0,0632 và khoảng tin cậy chứa 0, tức chưa đủ lực để kết luận. Đọc cùng ngân sách khoảng 2.000 token thì chênh lệch gần như bằng 0 — ưu thế thật của chunking này là tiết kiệm ngân sách đọc, nên nó quyết định trực tiếp chi phí và độ trễ từng lượt. "
    + "Đã thử cắt theo dòng để giữ nguyên con số tiền nhưng mất 4 trong 607 con số cần giữ. "
    + "Nguồn: main.tex:206-233 (Bảng 4); chi tiết ở nguon-so.md §RQ4.",
  );
}

// 14. Tiến độ + việc còn lại
{
  const s = content("Tiến độ · Việc còn lại", "77 trong 84 đầu việc đã đóng");
  img(s, "h3-tien-do.png", MX, 1.66, 7.9, 976 / 1600); // h = 4.82
  const x = MX + 7.9 + 0.32;
  const w = W - MX - x;
  kpi(s, x, 1.66, w, "77/84", "đầu việc đã đóng", { vs: 44, vh: 0.8 });
  rule(s, x, 2.78, w, HEX.hair, 1);
  bullets(s, [
    "UIT-DSC 2026: Recall 0,9440, hạng 8.",
    "Freeze 20/11; ba chương RQ1/RQ2/RQ4 viết sau.",
    { text: "Còn: kiến trúc + giao diện, hai tính năng, deploy.", bold: true },
  ], x, 2.94, w, 2.5, { fontSize: 18, spaceAfter: 14 });
  txt(s, "Không việc nào còn lại đòi đo lại số đã công bố.", x, 5.6, w, 0.7, { fontSize: 16, color: HEX.muted });
  s.addNotes(
    "Tính đến 14/11 em đã đóng 77 trong 84 đầu việc: phần lớn là retrieval pipeline, bộ đo, bốn câu hỏi nghiên cứu và sản phẩm. "
    + "Benchmark retrieval pipeline đã chạy qua cuộc thi UIT-DSC 2026: tháng 9 đạt 0,9440 trên bộ câu công khai, hạng 8. "
    + "Đóng băng tính năng 20/11, ba chương RQ1, RQ2, RQ4 viết sau đó; việc còn lại là chốt kiến trúc và giao diện, trang quản trị cho admin cùng tính năng đặt lịch hẹn luật sư, deploy và đóng gói. "
    + "Nguồn: nguon-so.md §Tiến độ — 84 đầu việc = 74 done + 3 wontfix + 7 mở; bản nộp 10/11 là 72/83. Mốc 20/11 theo PLAN.md:3.",
  );
}

pres.writeFile({ fileName: OUT }).then((f) => console.log("wrote", f));
