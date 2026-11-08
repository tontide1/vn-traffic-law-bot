import type { ReactNode } from "react";
import { Den, H2, Lbl, Mono, Note, Reveal, Row, Slide, Tbl } from "../design/parts";
import { C, MONO } from "../design/theme";

const code = (s: string) => <span style={{ fontFamily: MONO }}>{s}</span>;

const configRows: Row[] = [
  { cells: [code("b0 · b1"), <span>chỉ <b>từ khoá</b> (BM25) · chỉ <b>vector</b> (ngữ nghĩa)</span>] },
  {
    cells: [
      code("b2"),
      <span><b>hybrid</b> = từ khoá + vector, gộp bằng RRF. Đây là <b>mốc</b> mọi bảng so vào</span>,
    ],
  },
  {
    cells: [
      <span>{code("b2r1")} <Den>R1</Den></span>,
      <span>b2 + reranker <b>gốc</b> <Mono size={12}>AITeamVN/Vietnamese_Reranker</Mono>, chạy GPU</span>,
    ],
  },
  {
    cells: [
      <span>{code("b2r2")} <Den>R2</Den></span>,
      <span>b2 + reranker <b>đã fine-tune</b> trên dự án (<Mono size={12}>checkpoint-4500</Mono>)</span>,
    ],
  },
  {
    cells: [
      <span>{code("b2rj")} <Den>RJ</Den></span>,
      <span>b2 + <b>Jev</b> xếp lại qua <b>API</b> (Jev = model của TypeSafe, gọi qua OpenRouter)</span>,
    ],
  },
  { cells: [code("b2s1 · b2s1s3a"), <span>b2 + bước cấu trúc S1 · b2 + S1 + S3a</span>] },
  { cells: [code("rc"), <span><b>rerank-candidates</b>: đưa bao nhiêu ứng viên vào bước xếp lại</span>] },
  {
    cells: [
      code("k · N"),
      <span>số mảnh trả về; <Mono size={12}>k_arm</Mono> = k riêng của từng arm khi so cùng token</span>,
    ],
  },
];

const metricRows: Row[] = [
  {
    cells: [
      code("Recall@5/10"),
      <span>trong 5 (hoặc 10) mảnh đầu <b>có</b> điều luật đúng không. 0,70 = 70 % câu tìm ra. <b>Không</b> quan tâm đứng hạng mấy</span>,
    ],
  },
  { cells: [code("MRR"), <span><b>vị trí</b>: đúng ở hạng 1 tính 1,0 · hạng 2 tính 0,5 · hạng 10 tính 0,1, rồi lấy trung bình</span>] },
  {
    cells: [
      code("nDCG@10"),
      <span>chất lượng <b>cả danh sách</b> 10 mảnh, hạng càng cao càng nặng điểm; khác MRR ở chỗ tính <b>nhiều</b> kết quả đúng</span>,
    ],
  },
  {
    cells: [
      code("Δ · CI · p"),
      <span>chênh lệch so mốc · khoảng tin cậy 95 % · xác suất chênh lệch chỉ do may mắn. <b>p &lt; 0,05</b> mới đọc là khác thật; CI chứa 0 = chưa kết luận</span>,
    ],
  },
  {
    cells: [
      code("paired bootstrap"),
      <span>cách tính CI: rút lại mẫu <b>trên cùng bộ câu</b> 1.000 lần, nên so được từng cặp câu chứ không so hai nhóm rời</span>,
    ],
  },
  { cells: [code("p50 · p95"), <span><b>độ trễ</b>: nửa số câu nhanh hơn p50; 5 % câu chậm hơn p95 — p95 để thấy đuôi chậm</span>] },
  { cells: [code("$/1.000 câu"), <span><b>tiền</b> để trả lời 1.000 câu, chỉ tính phần gọi API</span>] },
  {
    cells: [
      code("degraded"),
      <span>số câu bị <b>hạ cấp</b> (API lỗi / timeout / hết quota ⇒ trả kết quả không rerank). Cổng đăng ký trước: <b>&lt; 1 %</b></span>,
    ],
  },
  {
    cells: [
      code("cùng số token"),
      <span>so <b>công bằng theo ngân sách token</b>: kiểu cắt nào cũng chỉ được ~2.000 token, nên số mảnh mỗi arm khác nhau</span>,
    ],
  },
];

const P: React.FC<{ children: ReactNode }> = ({ children }) => (
  <p style={{ fontSize: 13, lineHeight: 1.42, margin: "8px 0 0" }}>{children}</p>
);

export const Legend: React.FC = () => (
  <Slide
    sec="Cách đọc · ký hiệu và chỉ số"
    page={4}
    src="Chuỗi bước: retriever.py:1397-1436 · kiểu cắt: ADR-0029:20-36 · bước cấu trúc: docs/p3-ablation-registration.md:56-62"
  >
    <Reveal delay={0.05}>
      <H2 size={36} maxWidth="44ch">Ký hiệu và chỉ số — mỗi chỗ một dòng, để khỏi phải nhớ</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 36, marginTop: 16, fontSize: 13.5, lineHeight: 1.42 }}>
      <div>
        <Reveal delay={0.25}>
          <Lbl style={{ marginBottom: 6 }}>Tên cấu hình — chuỗi bước chạy</Lbl>
        </Reveal>
        <Tbl
          dense
          size={13.5}
          delay={0.3}
          cols={[{ width: 104 }, {}]}
          rows={configRows}
        />
        <Reveal delay={0.5}>
          <Lbl style={{ margin: "14px 0 6px" }}>Hai họ tên còn lại</Lbl>
        </Reveal>
        <Reveal delay={0.55}>
          <P>
            <b style={{ fontFamily: MONO }}>A0–A3b</b> — 5 <b>kiểu cắt văn bản</b> (RQ4): A0 theo Điều/Khoản/Điểm · A1
            cùng cây, trần 1024 · A2 cửa sổ trượt 512/50 không header · A3 như A2 + header ngoài trần · A3b header nằm{" "}
            <i>trong</i> trần 512.
          </P>
        </Reveal>
        <Reveal delay={0.62}>
          <P>
            <b style={{ fontFamily: MONO }}>S1 S2 S3a S3b</b> — 4 <b>bước cấu trúc</b> (RQ1): S1 tra theo địa chỉ nêu
            trong câu · S2 mở rộng sang provision được dẫn chiếu · S3a ghi chú hiệu lực (bãi bỏ / bị sửa) · S3b chuẩn
            hoá từ đời thường sang thuật ngữ luật.
          </P>
        </Reveal>
      </div>
      <div>
        <Reveal delay={0.35}>
          <Lbl style={{ marginBottom: 6 }}>Chỉ số — đo cái gì, và để làm gì</Lbl>
        </Reveal>
        <Tbl
          dense
          size={13.5}
          delay={0.4}
          cols={[{ width: 112 }, {}]}
          rows={metricRows}
        />
        <Reveal delay={0.6}>
          <Note style={{ marginTop: 12, paddingTop: 9, borderTop: `1px solid ${C.hair}`, fontSize: 12.5 }}>
            <b>Tầng câu hỏi</b> (dùng ở slide RQ4 theo tầng): <Mono>L1</Mono> nêu địa chỉ · <Mono>L2</Mono> đời thường ·{" "}
            <Mono>L3</Mono> cần nhiều provision · <Mono>compound</Mono> nhiều phần trong một câu.
          </Note>
        </Reveal>
      </div>
    </div>
  </Slide>
);
