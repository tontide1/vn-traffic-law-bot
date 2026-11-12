// Deck slide báo cáo tiến độ 10/11/2026 — node build.js -> deck.pptx.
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
        text: "Báo cáo tiến độ · 10/11/2026",
        options: { x: MX, y: FOOT_Y + 0.04, w: 6, h: 0.28, fontFace: FN, fontSize: 10.5, color: HEX.muted, margin: 0 },
      },
    },
  ],
  slideNumber: { x: 11.83, y: FOOT_Y + 0.04, w: 0.75, h: 0.28, fontFace: FN, fontSize: 10.5, color: HEX.muted, align: "right" },
});

// ---------- Helpers ----------
function txt(s, text, x, y, w, h, o = {}) {
  s.addText(text, { x, y, w, h, isTextBox: true, margin: 0, valign: "top", fontFace: FN, fontSize: 17, color: HEX.text, ...o });
}

function content(eyebrow, title) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  txt(s, eyebrow.toUpperCase(), MX, 0.42, CW, 0.26, { fontSize: 12, bold: true, color: HEX.muted, charSpacing: 1.6 });
  txt(s, title, MX, 0.72, CW, 0.58, { fontSize: 30, bold: true, color: HEX.dark, valign: "middle" });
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
  s.addText(runs, { x, y, w, h, isTextBox: true, margin: 0, valign: "top", fontFace: FN, fontSize: 17, color: HEX.text, ...o });
}

function img(s, file, x, y, w, ratio) {
  const h = w * ratio;
  s.addImage({ path: A(file), x, y, w, h });
  return h;
}

// Bảng: hàng đầu là tiêu đề cột; `align` theo cột; dòng `emphasize` là cấu hình đang dùng.
function table(s, x, y, colW, rows, o = {}) {
  const bodySize = o.fontSize || 15.5;
  const headSize = o.headSize || 13;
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
    x, y, colW, rowH: o.rowH || 0.46,
    border: { type: "solid", color: HEX.hair, pt: 1 },
    autoPage: false,
  });
}

function kpi(s, x, y, w, value, label, o = {}) {
  txt(s, value, x, y, w, o.vh || 0.72, { fontSize: o.vs || 40, bold: true, color: o.color || HEX.primary, valign: "middle" });
  txt(s, label, x, y + (o.vh || 0.72) + 0.04, w, o.lh || 0.5, { fontSize: o.ls || 13, color: HEX.muted });
}

function label(s, text, x, y, w) {
  txt(s, text.toUpperCase(), x, y, w, 0.24, { fontSize: 11.5, bold: true, color: HEX.primary, charSpacing: 1.2 });
}

function band(s, text, y, h = 0.72, o = {}) {
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y, w: CW, h, fill: { color: o.fill || HEX.light }, line: { color: o.fill || HEX.light, width: 0 } });
  txt(s, text, MX + 0.3, y, CW - 0.6, h, { fontSize: o.fontSize || 16, color: HEX.text, valign: "middle" });
}

// ---------- Slides ----------
// 1. Bìa
{
  const s = pres.addSlide({ masterName: "COVER" });
  s.addShape(pres.shapes.RECTANGLE, { x: MX, y: 1.6, w: 0.07, h: 2.0, fill: { color: HEX.primary }, line: { color: HEX.primary, width: 0 } });
  txt(s, "BÁO CÁO TIẾN ĐỘ ĐỒ ÁN · 10/11/2026", MX + 0.3, 1.6, 9, 0.3, { fontSize: 12.5, bold: true, color: HEX.primary, charSpacing: 1.8 });
  txt(s, "Trợ lý tra cứu luật giao thông", MX + 0.3, 1.98, 11.2, 1.05, { fontSize: 46, bold: true, color: HEX.dark, valign: "middle" });
  txt(s, "Hỏi đáp tiếng Việt: trả lời ngắn, kèm trích dẫn đúng điều khoản, nói rõ khi không đủ căn cứ.", MX + 0.3, 3.14, 10.5, 0.44, {
    fontSize: 18, color: HEX.muted,
  });
  rule(s, MX, 4.7, CW, HEX.hair, 1);
  const meta = [
    ["SINH VIÊN", "Phan Tấn Tài — 22684181", "DHKHDL18A"],
    ["GIẢNG VIÊN HƯỚNG DẪN", "ThS. Trần Tấn Thành", ""],
    ["NGÀY BÁO CÁO", "10/11/2026", ""],
  ];
  meta.forEach(([k, v1, v2], i) => {
    const x = MX + i * 4.0;
    txt(s, k, x, 5.0, 3.6, 0.26, { fontSize: 11, bold: true, color: HEX.primary, charSpacing: 1.4 });
    txt(s, v1, x, 5.32, 3.7, 0.34, { fontSize: 16, bold: true, color: HEX.text });
    if (v2) txt(s, v2, x, 5.68, 3.7, 0.3, { fontSize: 14, color: HEX.muted });
  });
  s.addNotes(
    "Báo cáo tiến độ đồ án trợ lý tra cứu luật giao thông, nộp ngày 10/11/2026. Deck đi theo đúng thứ tự báo cáo: bài toán và phạm vi, dữ liệu, kiến trúc, bốn câu hỏi nghiên cứu, rồi tiến độ và việc còn lại. "
    + "Nguồn: main.tex:15-19 (bìa); nội dung các slide sau lấy từ main.tex:21-260, số tra ở nguon-so.md.",
  );
}

// 2. Bài toán + phạm vi
{
  const s = content("Bài toán · Phạm vi", "Một hành vi, nhiều văn bản, nhiều cách gọi");
  txt(s, "Mỗi lần sửa luật là một lần dễ dẫn nhầm điều khoản đã bị thay thế.", MX, 1.54, 8.6, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  bullets(s, [
    "Vượt đèn đỏ nằm rải ở luật, nghị định, thông tư — cộng thêm văn bản hợp nhất.",
    "Người hỏi dùng lời thường (“chạy quá tốc độ”, “nồng độ cồn”); văn bản luật dùng thuật ngữ khác.",
    "Tra tay vì thế chậm và dễ dẫn nhầm điều khoản đã bị sửa.",
  ], MX, 2.1, 6.75, 2.4, { fontSize: 17, spaceAfter: 16 });

  card(s, 7.85, 2.02, 4.73, 1.98, { fill: HEX.white });
  label(s, "Sản phẩm", 8.13, 2.24, 4.2);
  bullets(s, [
    "Trả lời ngắn, kèm trích dẫn đúng điều khoản.",
    "Nói rõ khi không đủ căn cứ để trả lời.",
  ], 8.13, 2.58, 4.2, 1.3, { fontSize: 15.5, spaceAfter: 12 });

  band(s, "50 văn bản luật giao thông và y tế liên quan, tải từ thư viện pháp luật; phần trích dẫn đúng quan trọng ngang phần trả lời.", 5.12, 1.3);
  label(s, "Phạm vi", MX + 0.3, 5.32, 3);
  s.addNotes(
    "Bài toán: một hành vi như vượt đèn đỏ nằm rải ở luật, nghị định, thông tư của Bộ Công an, Bộ Xây dựng, Bộ Y tế, cộng thêm văn bản hợp nhất; người hỏi lại dùng lời thường nên tra tay chậm và dễ dẫn nhầm điều khoản đã bị sửa. "
    + "Vì vậy em làm một trợ lý hỏi đáp tiếng Việt: trả lời ngắn, kèm trích dẫn đúng điều khoản, và nói rõ khi không đủ căn cứ. "
    + "Phạm vi là 50 văn bản tải từ thư viện pháp luật; câu “quan trọng ngang phần trả lời” trong báo cáo bị cụt ý, ở đây viết lại cho đủ nghĩa. "
    + "Nguồn: main.tex:24-37.",
  );
}

// 3. Bốn câu hỏi nghiên cứu
{
  const s = content("Câu hỏi nghiên cứu", "Bốn câu hỏi, mỗi câu quyết định một bước của kiến trúc");
  const rows = [
    ["RQ1", "Cấu trúc", "Thêm bước nhận địa chỉ pháp lý và bước tra hiệu lực có tăng tỷ lệ tìm đúng điều khoản không?"],
    ["RQ2", "Xếp lại", "Đưa bao nhiêu ứng viên vào bước xếp lại, và xếp lại bằng mô hình ngôn ngữ có cho kết quả tốt hơn không?"],
    ["RQ3", "Trích dẫn", "Bước kiểm trích dẫn tất định có làm giảm số con số nằm ngoài đoạn dẫn không?"],
    ["RQ4", "Cắt đoạn", "Cắt đoạn theo cấu trúc điều khoản có tốt hơn cắt đều không?"],
  ];
  rows.forEach(([tag, name, q], i) => {
    const y = 1.78 + i * 1.32;
    txt(s, tag, MX, y + 0.08, 1.1, 0.4, { fontSize: 15, bold: true, color: HEX.primary, charSpacing: 1.2, valign: "middle" });
    txt(s, name, MX + 1.15, y, 3.1, 0.56, { fontSize: 21, bold: true, color: HEX.dark, valign: "middle" });
    txt(s, q, MX + 4.5, y, 7.33, 0.56, { fontSize: 16.5, color: HEX.text, valign: "middle" });
    if (i < rows.length - 1) rule(s, MX, y + 1.14, CW, HEX.hair, 1);
  });
  s.addNotes(
    "Bốn câu hỏi nghiên cứu, mỗi câu ứng với một quyết định trong kiến trúc: RQ1 là có thêm bước nhận địa chỉ pháp lý và bước tra hiệu lực vào mặc định không; RQ2 là đưa bao nhiêu ứng viên vào bước xếp lại và có dùng mô hình ngôn ngữ để xếp lại không; "
    + "RQ3 là có bắt buộc kiểm trích dẫn trước khi trả lời; RQ4 là cắt đoạn theo cấu trúc điều khoản hay cắt đều. "
    + "Nguồn: main.tex:38-50.",
  );
}

// 4. Dữ liệu
{
  const s = content("Dữ liệu", "Từ văn bản gốc tới dữ liệu tra cứu");
  img(s, "h1-pipeline.png", MX, 1.62, CW, 380 / 1600); // h = 2.81
  const cols = [
    ["Đánh chỉ mục", "28 trong 50 văn bản đã đánh chỉ mục đầy đủ."],
    ["Quan hệ", "Sửa đổi — thay thế — hợp nhất, kèm trạng thái hiệu lực theo ngày."],
    ["Lưu trữ", "PostgreSQL giữ quan hệ và hiệu lực; Qdrant giữ véc-tơ 1024 chiều."],
  ];
  rule(s, MX, 4.86, CW, HEX.hair, 1);
  cols.forEach(([h, d], i) => {
    const x = MX + i * 4.0;
    txt(s, h, x, 5.08, 3.5, 0.32, { fontSize: 16, bold: true, color: HEX.dark });
    txt(s, d, x, 5.46, 3.55, 1.0, { fontSize: 14.5, color: HEX.text });
    if (i > 0) s.addShape(pres.shapes.LINE, { x: x - 0.32, y: 5.08, w: 0, h: 1.0, line: { color: HEX.hair, width: 1 } });
  });
  s.addNotes(
    "Kho dữ liệu gồm 50 văn bản luật giao thông và y tế liên quan, trong đó 28 văn bản đã đánh chỉ mục đầy đủ; từ đó ra 32.040 điều khoản, 4.947 quan hệ sửa đổi — thay thế — hợp nhất kèm trạng thái hiệu lực theo ngày, và 3.190 đoạn trích để tìm kiếm. "
    + "PostgreSQL giữ quan hệ và hiệu lực, Qdrant giữ véc-tơ 1024 chiều của từng đoạn. "
    + "Nguồn: main.tex:52-65 (bốn số lấy từ Hình 1); 28/50 đánh chỉ mục theo docs/reports/AGENTS.md:70; corpus 2026-10-08 theo nguon-so.md §Dữ liệu.",
  );
}

// 5. Kiến trúc hai chặng
{
  const s = content("Kiến trúc", "Hai chặng: dựng dữ liệu một lần, trả lời mỗi lượt");
  img(s, "h2-pipeline-rag.png", MX, 1.62, 6.6, 1260 / 1600); // h = 5.2
  const x = MX + 6.6 + 0.3;
  const w = W - MX - x;
  label(s, "Dữ liệu nạp một lần", x, 1.66, w);
  txt(s, "Mỗi lần nạp: cắt đoạn, mã hoá bằng Vietnamese_Embedding thành véc-tơ 1024 chiều → Qdrant; quan hệ và hiệu lực → PostgreSQL.", x, 1.96, w, 1.0, {
    fontSize: 13.5, color: HEX.text,
  });
  rule(s, x, 3.16, w, HEX.hair, 1);
  label(s, "Mỗi lượt hỏi — ba bước", x, 3.28, w);
  const steps = [
    ["Đọc câu hỏi", "viết lại, tách câu ghép, nhận loại phương tiện"],
    ["Tìm kiếm", "từ khoá ∥ ngữ nghĩa, gộp bằng RRF, xếp lại 20 ứng viên"],
    ["Chốt", "tra cấu trúc, giữ 10 đoạn, sinh câu trả lời"],
  ];
  steps.forEach(([h2, d], i) => {
    const y = 3.6 + i * 0.72;
    txt(s, h2, x, y, w, 0.28, { fontSize: 15, bold: true, color: HEX.dark });
    txt(s, d, x, y + 0.28, w, 0.4, { fontSize: 13, color: HEX.muted });
  });
  rule(s, x, 5.82, w, HEX.hair, 1);
  txt(s, "Hai ngưỡng chặn: cổng quyết định ở đầu lượt và bước kiểm trích dẫn sau khi sinh — trượt thì sinh lại một lần, trượt nữa thì từ chối.", x, 5.94, w, 0.86, {
    fontSize: 13.5, color: HEX.text,
  });
  s.addNotes(
    "Chặng khởi tạo chạy mỗi lần nạp dữ liệu: cắt đoạn, mã hoá thành véc-tơ 1024 chiều vào Qdrant, còn quan hệ và trạng thái hiệu lực vào PostgreSQL. "
    + "Chặng trả lời chạy mỗi lượt hỏi, ba bước: đọc câu hỏi, tìm kiếm hai đường (BM25 cho câu nêu đúng thuật ngữ, ngữ nghĩa cho câu văn theo lời thường) rồi gộp và xếp lại 20 ứng viên, cuối cùng tra cấu trúc để giữ 10 đoạn và sinh câu trả lời. "
    + "Hai ngưỡng chặn nằm ở hai đầu: cổng quyết định trước khi chạy và bước kiểm trích dẫn sau khi sinh. "
    + "Nguồn: main.tex:67-107.",
  );
}

// 6. Cổng quyết định Jev
{
  const s = content("Kiến trúc · Cổng quyết định", "Cổng Jev hỏi bốn câu trước khi chạy pipeline");
  txt(s, "Jev trả xác suất cho bốn câu hỏi trong một lượt, không sinh văn bản.", MX, 1.54, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.06, [3.5, 5.1, 3.233], [
    ["Câu hỏi của cổng", "Dùng để", "Ngưỡng"],
    ["Ý định câu hỏi", "Chặn câu xã giao và câu ngoài phạm vi", "đang tắt"],
    ["Khớp câu trả lời dựng sẵn", "Đi tắt: trả lời ngay, không gọi mô hình", "≥ 0,90"],
    ["Loại phương tiện", "Điều kiện của đường đi tắt", "trùng loại xe"],
    ["Tín hiệu injection", "Chặn yêu cầu sai lệch", "0,70 · 27/31"],
  ], { rowH: 0.54, fontSize: 15.5, align: ["left", "left", "right"], emphasize: [2] });
  txt(s, "Đi tắt chỉ khi đủ bốn điều kiện: khớp ≥ 0,90, đúng loại phương tiện, đúng bản dữ liệu, và điểm khớp truy hồi ≥ 0,60.", MX, 5.1, CW, 0.34, {
    fontSize: 15.5, color: HEX.text,
  });
  txt(s, "Trượt cả bốn câu thì chạy pipeline đầy đủ. Jev lỗi, chậm hoặc hết hạn mức thì lượt hỏi vẫn trả lời bằng đường tất định và ghi rõ đã hạ cấp.", MX, 5.56, CW, 0.66, {
    fontSize: 15.5, color: HEX.muted,
  });
  s.addNotes(
    "Cổng quyết định dùng Jev, model chỉ trả quyết định có xác suất chứ không sinh văn bản. Bốn câu hỏi theo thứ tự: ý định câu hỏi, khớp câu trả lời dựng sẵn, loại phương tiện, tín hiệu injection. "
    + "Lớp ý định hiện đang tắt vì chưa chốt được ngưỡng phù hợp; lớp đi tắt cần khớp ≥ 0,90 kèm đúng loại phương tiện, đúng bản dữ liệu và điểm khớp truy hồi ≥ 0,60; lớp injection đặt ngưỡng 0,70, chặn đúng 27/31 câu thử và không chặn câu nào trong bộ thử hợp lệ. "
    + "Nguồn: main.tex:80-95 (bốn lớp, 0,70, 0,90, 0,60); thứ tự và tên bốn câu hỏi theo ADR-0024.",
  );
}

// 7. Bốn mô hình, bốn việc
{
  const s = content("Kiến trúc · Mô hình", "Bốn mô hình, bốn việc");
  txt(s, "Mỗi mô hình giữ đúng một vai, để chi phí và độ trễ của từng bước đo được riêng.", MX, 1.54, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  const rows = [
    ["DeepSeek V4.1 Flash", "Đọc câu hỏi và viết câu trả lời", "Một mô hình cho cả hai vai nên chi phí và độ trễ dễ đoán."],
    ["Jev", "Xếp lại thứ tự ứng viên và làm cổng quyết định", "Bật mặc định từ 08/11; xếp lại 20 ứng viên là cấu hình đang dùng."],
    ["AITeamVN Vietnamese_Embedding", "Tìm theo ngữ nghĩa", "Câu hỏi nói theo lời thường vẫn tìm được đoạn luật liên quan."],
    ["AITeamVN Vietnamese_Reranker", "Xếp hạng ứng viên sau khi truy vấn", "Dùng làm đối chứng cho RQ2; đã bỏ khỏi mặc định."],
  ];
  rows.forEach(([name, job, note], i) => {
    const y = 2.1 + i * 1.14;
    txt(s, name, MX, y, 4.3, 0.62, { fontSize: 18, bold: true, color: HEX.dark, valign: "middle" });
    txt(s, job, MX + 4.55, y, 7.28, 0.36, { fontSize: 16, color: HEX.text });
    txt(s, note, MX + 4.55, y + 0.38, 7.28, 0.36, { fontSize: 13.5, color: HEX.muted });
    if (i < rows.length - 1) rule(s, MX, y + 1.0, CW, HEX.hair, 1);
  });
  s.addNotes(
    "Bốn mô hình, mỗi cái một việc. DeepSeek V4.1 Flash vừa đọc câu hỏi vừa viết câu trả lời, cố ý dùng một mô hình cho cả hai vai để chi phí và độ trễ dễ đoán. "
    + "Jev xếp lại thứ tự ứng viên và làm cổng quyết định; nó chỉ trả quyết định có xác suất, không sinh văn bản. "
    + "Vietnamese_Embedding lo phần tìm theo ngữ nghĩa, Vietnamese_Reranker là model xếp hạng cục bộ dùng làm đối chứng trong RQ2 và đã bị bỏ khỏi mặc định vì hơn 11 giây mỗi lượt. "
    + "Nguồn: main.tex:96-103, main.tex:179; Jev bật mặc định theo ADR-0030.",
  );
}

// 8. RQ1 — ba phương án truy hồi
{
  const s = content("RQ1 · Cấu trúc", "Bước nhận địa chỉ là bước tốt nhất");
  txt(s, "95 câu hỏi chuẩn. Tỷ lệ tìm đúng = có điều khoản đúng trong 10 kết quả đầu.", MX, 1.54, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.06, [4.833, 3.5, 3.5], [
    ["Phương án", "Tìm đúng trong 10", "Thứ hạng trung bình"],
    ["Từ khoá + ngữ nghĩa", "0,7000", "0,5362"],
    ["Thêm nhận địa chỉ pháp lý", "0,8053", "0,6587"],
    ["Thêm tra hiệu lực (đang dùng)", "0,8000", "0,3797"],
  ], { rowH: 0.56, fontSize: 16.5, emphasize: [3] });
  bullets(s, [
    { text: "Bước nhận địa chỉ: tỷ lệ tìm đúng tăng 0,1053; ở nhóm 12 câu có nêu địa chỉ, tỷ lệ lên 1,0000.", bold: true },
    "Trần của tầng khó: 30 câu không nêu địa chỉ, điều khoản hay căn cứ pháp lý — trần truy hồi 0,5333, là giới hạn của dữ liệu.",
  ], MX, 4.7, CW, 1.5, { fontSize: 16, spaceAfter: 14 });
  s.addNotes(
    "Ba phương án truy hồi trên cùng 95 câu hỏi chuẩn. Tìm theo từ khoá cộng ngữ nghĩa được 0,7000 tỷ lệ tìm đúng trong 10 kết quả, thứ hạng trung bình 0,5362. "
    + "Thêm bước nhận địa chỉ pháp lý lên 0,8053 và 0,6587 — đây là bước tốt nhất, chênh 0,1053, p nhỏ hơn 0,05; riêng nhóm 12 câu có nêu địa chỉ thì tỷ lệ là 1,0000. "
    + "Thêm bước tra hiệu lực giữ tỷ lệ tìm đúng ở 0,8000 nhưng kéo thứ hạng trung bình xuống 0,3797, sang slide sau. "
    + "Nguồn: main.tex:132-150 (Bảng 1); số chi tiết ở nguon-so.md §RQ1.",
  );
}

// 9. RQ1 — giá của bước tra hiệu lực
{
  const s = content("RQ1 · Giá của bước tra hiệu lực", "Đúng văn bản còn hiệu lực, trả giá bằng thứ hạng");
  const metric = (x, y, value, note, o = {}) => {
    txt(s, value, x, y, 2.5, 0.78, { fontSize: o.vs || 32, bold: true, color: o.color || HEX.primary, valign: "middle" });
    txt(s, note, x, y + 0.8, 2.5, 0.6, { fontSize: 12.5, color: HEX.muted });
  };
  const cards = [
    ["Bật tra hiệu lực — đang dùng", HEX.light, [["0,8000", "tỷ lệ tìm đúng trong 10", { color: HEX.dark }], ["0,3797", "thứ hạng trung bình", {}]]],
    ["Chỉ thêm nhận địa chỉ", HEX.white, [["0,8053", "tỷ lệ tìm đúng trong 10", { color: HEX.muted }], ["0,6587", "thứ hạng trung bình", { color: HEX.muted }]]],
  ];
  cards.forEach(([head, fill, vals], i) => {
    const x = MX + i * 6.05, w = 5.78;
    card(s, x, 1.7, w, 2.45, { fill, border: fill === HEX.white ? HEX.hair : fill });
    label(s, head, x + 0.32, 1.92, w - 0.64);
    metric(x + 0.32, 2.4, vals[0][0], vals[0][1], { color: vals[0][2].color });
    metric(x + 3.0, 2.4, vals[1][0], vals[1][1], { color: vals[1][2].color });
  });
  bullets(s, [
    "Chênh 0,1565 thứ hạng, p = 0,004: chênh lệch có ý nghĩa thống kê, còn tỷ lệ tìm đúng gần như giữ nguyên.",
    "Bước tra hiệu lực loại điều khoản đã bị thay thế và thêm điều khoản hợp nhất tương ứng.",
    { text: "Vẫn bật, vì đúng văn bản còn hiệu lực quan trọng hơn thứ hạng của điều khoản.", bold: true },
  ], MX, 4.52, CW, 2.1, { fontSize: 16, spaceAfter: 16 });
  s.addNotes(
    "Bước tra hiệu lực giữ nguyên tỷ lệ tìm đúng — 0,8000 so 0,8053 — nhưng làm xấu thứ hạng: 0,3797 so 0,5362, chênh 0,1565, p = 0,004. Em vẫn chọn bật, vì đúng văn bản còn hiệu lực quan trọng hơn thứ hạng của điều khoản. "
    + "Cách làm: dùng bảng quan hệ để loại điều khoản đã bị thay thế và thêm điều khoản hợp nhất tương ứng. "
    + "Nguồn: main.tex:147-149 (ΔMRR 0,1565, p = 0,004); main.tex:126-129 (bước tra hiệu lực); bảng số ở nguon-so.md §RQ1.",
  );
}

// 10. RQ2 — hai mươi ứng viên
{
  const s = content("RQ2 · Xếp lại", "Hai mươi ứng viên là đủ");
  const cards = [
    ["255 câu thử", "0,7020", "0,7314", "p = 0,016"],
    ["95 câu chuẩn", "0,8000", "0,8825", "p = 0,000"],
  ];
  cards.forEach(([set, before, after, p], i) => {
    const x = MX + i * 6.05, w = 5.78;
    card(s, x, 1.72, w, 2.12, { fill: HEX.white });
    label(s, set, x + 0.32, 1.92, w - 0.64);
    txt(s, before, x + 0.32, 2.26, 2.1, 0.84, { fontSize: 28, bold: true, color: HEX.muted, valign: "middle" });
    txt(s, "→", x + 2.44, 2.26, 0.42, 0.84, { fontSize: 24, color: HEX.muted, align: "center", valign: "middle" });
    txt(s, after, x + 2.9, 2.26, w - 3.2, 0.84, { fontSize: 38, bold: true, color: HEX.primary, valign: "middle" });
    txt(s, p + "  ·  tỷ lệ tìm đúng trong 10 kết quả đầu", x + 0.32, 3.2, w - 0.64, 0.34, { fontSize: 13, color: HEX.muted });
  });
  bullets(s, [
    "Lên 35 ứng viên: hơn 0,0020 — trong nhiễu, mà chi phí gấp 1,65 lần.",
    { text: "Xuống 10 ứng viên: mất 0,0588 tỷ lệ tìm đúng, p nhỏ hơn 0,05.", bold: true },
  ], MX, 4.2, CW, 1.1, { fontSize: 16, spaceAfter: 12 });
  rule(s, MX, 5.62, CW, HEX.hair, 1);
  txt(s, "Mức tăng trên bộ chuẩn (0,0825) lớn hơn trên bộ thử (0,0294) vì câu chuẩn dài hơn và nêu tình huống thay vì nêu từ khoá.", MX, 5.76, CW, 0.4, {
    fontSize: 14.5, color: HEX.muted,
  });
  s.addNotes(
    "Hai mươi là đủ. Trên 255 câu thử, xếp lại đưa tỷ lệ tìm đúng từ 0,7020 lên 0,7314, p = 0,016; trên 95 câu chuẩn từ 0,8000 lên 0,8825, p = 0,000. "
    + "Lên 35 ứng viên chỉ hơn 0,0020 — trong nhiễu — mà chi phí gấp 1,65 lần; xuống 10 ứng viên mất 0,0588, p nhỏ hơn 0,05. "
    + "Mức tăng trên bộ chuẩn lớn hơn bộ thử vì câu chuẩn dài hơn và nêu tình huống thay vì nêu từ khoá. "
    + "Nguồn: main.tex:155-177; số chi tiết ở nguon-so.md §RQ2 và ADR-0030.",
  );
}

// 11. RQ2 — giá của bước xếp lại
{
  const s = content("RQ2 · Giá của bước xếp lại", "760 mili-giây và 0,37 đô-la cho mỗi 1.000 câu");
  kpi(s, MX, 1.86, 6.2, "760 ms", "thêm vào mỗi lượt khi xếp lại 20 ứng viên", { vs: 50, vh: 0.9 });
  rule(s, MX, 3.36, 6.2, HEX.hair, 1);
  kpi(s, MX, 3.5, 6.2, "hơn 11 giây", "nếu xếp lại cục bộ bằng model Reranker — đã bỏ", { vs: 38, vh: 0.74, color: HEX.muted });
  rule(s, MX, 4.94, 6.2, HEX.hair, 1);
  txt(s, "Mỗi lượt trả lời trung vị 11,3 giây; bước xếp lại là phần tăng thêm chấp nhận được, còn xếp lại cục bộ thì không.", MX, 5.06, 6.2, 0.62, {
    fontSize: 14, color: HEX.text,
  });

  label(s, "Đô-la cho mỗi 1.000 câu", 7.35, 1.86, 5.2);
  table(s, 7.35, 2.2, [3.2, 2.03], [
    ["Ứng viên", "Chi phí"],
    ["10", "0,19"],
    ["20 (đang dùng)", "0,37"],
    ["35", "0,61"],
  ], { rowH: 0.56, fontSize: 15.5, emphasize: [2] });
  txt(s, "Chi phí tăng theo số ứng viên, nên mức 20 là điểm dừng có lý do.", 7.35, 4.6, 5.23, 0.4, { fontSize: 14, color: HEX.muted });
  band(s, "Đổi lại: +0,0294 tỷ lệ tìm đúng trên 255 câu thử, +0,0825 trên 95 câu chuẩn.", 5.92, 0.72, { fontSize: 16 });
  s.addNotes(
    "Giá của bước xếp lại: khoảng 760 mili-giây mỗi lượt và 0,37 đô-la cho mỗi 1.000 câu. "
    + "Chi phí theo số ứng viên: 10 ứng viên 0,19; 20 ứng viên 0,37; 35 ứng viên 0,61 đô-la cho 1.000 câu. "
    + "Cách xếp lại cục bộ bằng model Reranker từng thử tốn hơn 11 giây mỗi lượt nên đã bỏ. "
    + "Nguồn: main.tex:104-105, main.tex:161-164, main.tex:175, main.tex:179; 11,3 giây theo main.tex:189.",
  );
}

// 12. RQ3 — kiểm trích dẫn
{
  const s = content("RQ3 · Trích dẫn", "Kiểm trích dẫn xoá hẳn số nằm ngoài đoạn dẫn");
  txt(s, "100 câu chuẩn, trong đó 11 câu hỏi có con số (mức phạt, thời hạn, nồng độ).", MX, 1.54, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.06, [4.833, 3.5, 3.5], [
    ["Chế độ", "Tỷ lệ số đúng", "Số nằm ngoài đoạn dẫn"],
    ["Không kiểm tra", "0,610", "0,025"],
    ["Có kiểm tra (đang dùng)", "0,583", "0,000"],
  ], { rowH: 0.56, fontSize: 16.5, emphasize: [2] });
  bullets(s, [
    "Giá phải trả: 0,027 tỷ lệ số đúng, khoảng tin cậy 95% chứa 0 (p = 0,132) — chưa tách khỏi nhiễu.",
    "Ở nhóm câu có con số, tỷ lệ đúng nhích lên 0,684 → 0,710.",
    { text: "Vẫn bật mặc định: bước này chặn đúng loại lỗi nguy hiểm nhất — trích một mức phạt không có trong điều khoản được dẫn.", bold: true },
  ], MX, 4.5, CW, 2.1, { fontSize: 16, spaceAfter: 14 });
  s.addNotes(
    "Bước kiểm trích dẫn xoá hẳn số nằm ngoài đoạn dẫn: từ 0,025 xuống 0,000. Giá phải trả là 0,027 tỷ lệ số đúng, nhưng khoảng tin cậy 95% chứa 0, p = 0,132, tức chưa tách khỏi nhiễu. "
    + "Em vẫn bật mặc định vì bước này chặn đúng loại lỗi nguy hiểm nhất: trích một mức phạt không có trong điều khoản được dẫn. Ở nhóm câu có con số, tỷ lệ đúng còn nhích lên 0,684 → 0,710. "
    + "Nguồn: main.tex:183-204 (Bảng 3); Δ chi tiết ở nguon-so.md §RQ3.",
  );
}

// 13. RQ4 — cắt đoạn
{
  const s = content("RQ4 · Cắt đoạn", "Cắt theo cấu trúc hơn cắt đều 0,1549");
  txt(s, "255 câu thử. Mỗi đoạn là một khoản trọn vẹn, giữ tiêu đề điều và số hiệu ở đầu đoạn.", MX, 1.54, CW, 0.34, {
    fontSize: 16, color: HEX.muted,
  });
  table(s, MX, 2.06, [4.3, 3.2, 4.333], [
    ["Cách cắt đoạn", "Tìm đúng trong 10", "Chênh lệch (CI 95%)"],
    ["Cắt đều theo số ký tự", "0,4667", "mốc"],
    ["Cắt theo cửa sổ trượt", "0,5216", "+0,0549 [+0,0216; +0,0922]"],
    ["Theo cấu trúc (đang dùng)", "0,6216", "+0,1549 [+0,1039; +0,2118]"],
  ], { rowH: 0.56, fontSize: 16, emphasize: [3] });
  bullets(s, [
    "95 câu chuẩn: chênh lệch còn 0,0632 và khoảng tin cậy chứa 0 — chưa đủ lực để kết luận.",
    "Đọc cùng ngân sách khoảng 2.000 token: chênh lệch gần như bằng 0; ưu thế thật của cách cắt này là tiết kiệm ngân sách đọc.",
    "Đã thử cắt theo dòng để giữ nguyên con số tiền, nhưng mất 4 trong 607 con số, nên không chọn làm mặc định.",
  ], MX, 4.62, CW, 2.2, { fontSize: 15.5, spaceAfter: 12 });
  s.addNotes(
    "Trên 255 câu thử, cắt theo cấu trúc điều khoản hơn cắt đều 0,1549, khoảng tin cậy [+0,1039; +0,2118], p nhỏ hơn 0,05; cửa sổ trượt ở giữa với +0,0549. "
    + "Trên 95 câu chuẩn, chênh lệch chỉ còn 0,0632 và khoảng tin cậy chứa 0, tức chưa đủ lực để kết luận. Đọc cùng ngân sách khoảng 2.000 token thì chênh lệch gần như bằng 0 — ưu thế thật của cách cắt này là tiết kiệm ngân sách đọc, nên nó quyết định trực tiếp chi phí và độ trễ từng lượt. "
    + "Đã thử cắt theo dòng để giữ nguyên con số tiền nhưng mất 4 trong 607 con số cần giữ. "
    + "Nguồn: main.tex:206-233 (Bảng 4); chi tiết ở nguon-so.md §RQ4.",
  );
}

// 14. Tiến độ + việc còn lại
{
  const s = content("Tiến độ · Việc còn lại", "77 trong 84 đầu việc đã đóng, còn deploy và đóng gói");
  img(s, "h3-tien-do.png", MX, 1.7, 8.0, 976 / 1600); // h = 4.88
  const x = MX + 8.0 + 0.3;
  const w = W - MX - x;
  kpi(s, x, 1.7, w, "77/84", "đầu việc đã đóng", { vs: 40, vh: 0.72 });
  rule(s, x, 2.72, w, HEX.hair, 1);
  bullets(s, [
    "UIT-DSC 2026 tháng 9: 0,9440 trên bộ câu công khai, hạng 8.",
    "Đóng băng tính năng 20/11: ba chương RQ1, RQ2, RQ4 viết sau đó.",
    { text: "Còn lại: chốt kiến trúc và giao diện, hai tính năng mới, deploy và đóng gói.", bold: true },
  ], x, 2.88, w, 2.6, { fontSize: 14, spaceAfter: 14 });
  txt(s, "Không việc nào còn lại đòi đo lại số đã công bố.", x, 5.66, w, 0.62, { fontSize: 13.5, color: HEX.muted });
  s.addNotes(
    "Tính đến 13/11 em đã đóng 77 trong 84 đầu việc: phần lớn là pipeline truy hồi, bộ đo, bốn câu hỏi nghiên cứu và sản phẩm. "
    + "Benchmark pipeline truy hồi đã chạy qua cuộc thi UIT-DSC 2026: tháng 9 đạt 0,9440 trên bộ câu công khai, hạng 8. "
    + "Đóng băng tính năng 20/11, ba chương RQ1, RQ2, RQ4 viết sau đó; việc còn lại là chốt kiến trúc và giao diện, trang quản trị cho admin cùng tính năng đặt lịch hẹn luật sư, deploy và đóng gói. "
    + "Nguồn: nguon-so.md §Tiến độ — 13/11: 84 đầu việc = 74 done + 3 wontfix + 7 mở; bản nộp 10/11 là 72/83. Mốc 20/11 theo PLAN.md:3.",
  );
}

pres.writeFile({ fileName: OUT }).then((f) => console.log("wrote", f));
