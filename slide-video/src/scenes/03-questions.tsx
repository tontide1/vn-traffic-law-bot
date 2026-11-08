import { H2, H3, Lbl, Reveal, Slide } from "../design/parts";
import { C } from "../design/theme";

const RQ = [
  {
    lbl: "RQ1 · cấu trúc",
    q: "Hiểu cấu trúc luật thì tìm đúng chỗ hơn bao nhiêu?",
    d: "Quyết định: có đầu tư vào tra theo địa chỉ pháp lý không.",
  },
  {
    lbl: "RQ2 · xếp lại thứ tự",
    q: "Bước rerank có thật sự cần, và mua được gì trên mỗi 100 ms / mỗi 1.000 câu?",
    d: "Quyết định: mua GPU hay trả tiền API — hay bỏ hẳn bước này.",
  },
  {
    lbl: "RQ3 · trích dẫn",
    q: "Kiểm tra trích dẫn tự động giảm được bao nhiêu số sai?",
    d: "Quyết định: có bật cổng chặn trước khi trả lời không.",
  },
  {
    lbl: "RQ4 · chia văn bản",
    q: "Cắt văn bản theo Điều–Khoản hay theo cửa sổ trượt thì tìm tốt hơn?",
    d: "Quyết định: có giữ cấu trúc pháp lý trong kho dữ liệu không.",
  },
];

export const Questions: React.FC = () => (
  <Slide sec="Bốn câu hỏi nghiên cứu" page={3} src="PLAN.md:9-12 (phát biểu gốc)">
    <Reveal delay={0.05}>
      <H2>Bốn câu hỏi, mỗi câu trả lời một thứ sẽ dùng để xây sản phẩm</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "26px 46px", marginTop: 30 }}>
      {RQ.map((r, i) => (
        <Reveal key={r.lbl} delay={0.3 + i * 0.16}>
          <div style={{ borderTop: `1px solid ${C.rule}`, paddingTop: 12 }}>
            <Lbl>{r.lbl}</Lbl>
            <H3 style={{ marginTop: 7 }}>{r.q}</H3>
            <p style={{ marginTop: 9, fontSize: 16, lineHeight: 1.5, color: C.muted, margin: "9px 0 0" }}>{r.d}</p>
          </div>
        </Reveal>
      ))}
    </div>
  </Slide>
);
