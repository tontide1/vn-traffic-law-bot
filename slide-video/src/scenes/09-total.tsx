import { H2, Note, Reveal, Row, Slide, Son, Tbl } from "../design/parts";
import { C } from "../design/theme";

const rows: Row[] = [
  {
    cells: [
      <b>RQ1</b>,
      <Son>xong</Son>,
      <span style={{ color: C.muted }}>dev 255 câu + gold 95 câu, bảng 10 hàng</span>,
      <span style={{ color: C.muted }}>kiểm chứng độc lập; câu chữ mục S3b</span>,
    ],
  },
  {
    cells: [
      <b>RQ2</b>,
      <Son>xong 06/11</Son>,
      <span style={{ color: C.muted }}>4 cấu hình trên cùng trục, 6 điểm, Δ + CI</span>,
      <span style={{ color: C.muted }}>—</span>,
    ],
  },
  {
    cells: [
      <b>RQ3</b>,
      <Son>xong</Son>,
      <span style={{ color: C.muted }}>gold 100 câu, hai chế độ, chương đã viết</span>,
      <span style={{ color: C.muted }}>chấm lại mẫu trích dẫn (cần người)</span>,
    ],
  },
  {
    cells: [
      <b>RQ4</b>,
      <Son>xong</Son>,
      <span style={{ color: C.muted }}>5 arm × 2 ngân sách × 2 mức, dev + gold</span>,
      <span style={{ color: C.muted }}>phân tích theo tầng (rẻ, chưa làm)</span>,
    ],
  },
];

export const Total: React.FC = () => (
  <Slide sec="Bảng tổng" page={9} src="TODO.md:9-15 · HANDOFF.md:123-127">
    <Reveal delay={0.05}>
      <H2>“Xong” nghĩa là có số và có bảng — không phải có chương</H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 28 }}
      cols={[{ label: "Câu hỏi", width: 230 }, { label: "Trạng thái", width: 96 }, { label: "Có gì" }, { label: "Còn gì", width: 300 }]}
      rows={rows.map((r) => ({ cells: [<>{r.cells[0]} cấu trúc</>, ...r.cells.slice(1)] }))}
    />
    <Reveal delay={0.6}>
      <Note style={{ marginTop: 26 }}>
        Chương viết sau freeze 20/11/2026 — chưa có chương nào cho RQ1, RQ2, RQ4, và điều đó <b>không</b> tính là thiếu
        theo định nghĩa đã chốt.
      </Note>
    </Reveal>
  </Slide>
);
