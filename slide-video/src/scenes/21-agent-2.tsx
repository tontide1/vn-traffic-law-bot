import { H2, Mono, Reveal, Row, Slide, Tbl } from "../design/parts";
import { C } from "../design/theme";

const muted = { color: C.muted } as const;

const rows: Row[] = [
  {
    cells: [
      "5",
      <span><b>Bỏ hẳn hàng “rj”</b> (bản có tra theo địa chỉ) khỏi lượt đo RQ2</span>,
      <span style={muted}>Ba hàng còn lại không có S1 nên không so được; tiết kiệm ~$0,11. Đổi lại: bảng RQ2 không nói được “Jev + cấu trúc” mạnh cỡ nào</span>,
      <Mono size={12}>HANDOFF.md:297-301</Mono>,
    ],
  },
  {
    cells: [
      "6",
      <span><b>Không</b> thêm <Mono size={12}>degraded_reason</Mono> vào output (hoãn, ghi nợ)</span>,
      <span style={muted}>Cái giá trả ngay: không biết vì sao 2/255 và 7/255 câu hạ cấp ⇒ cổng “hạ cấp &lt; 1 %” không kiểm được nguyên nhân</span>,
      <Mono size={12}>ticket 07:270-285</Mono>,
    ],
  },
  {
    cells: [
      "7",
      <span>Thêm khoá <Mono size={12}>jev</Mono> + <Mono size={12}>top10</Mono> vào output của công cụ đo</span>,
      <span style={muted}>Đổi định dạng dữ liệu các lượt cũ cũng đọc; làm <b>sau</b> khi reviewer chỉ ra không có cách đo tiền và độ ổn định. Gói trong một commit riêng</span>,
      <Mono size={12}>commit a735b80</Mono>,
    ],
  },
  {
    cells: [
      "8",
      <span>Lượt hỏng thì chạy lại bằng <b>tag mới</b> (<Mono size={12}>rc20c</Mono>), không ghi đè</span>,
      <span style={muted}>Vì output ghi đè không nguyên tử; ghi đè là mất cặp so độ ổn định và mất bản ghi của trần tiền</span>,
      <Mono size={12}>ticket 07:169</Mono>,
    ],
  },
  {
    cells: [
      "9",
      <span><b>Nâng trần probe</b> từ &lt; $0,005 (kế hoạch trong ticket 15) lên <b>$0,05</b></span>,
      <span style={muted}>Dưới $0,005 không đủ ~10 câu × 5 shape để thấy 429 và cơ cấu request; thực chi $0,02499, vẫn dưới trần. Chủ dự án duyệt <b>việc</b> probe, trần là agent tự nâng</span>,
      <Mono size={12}>HANDOFF.md:256 · ticket 15:66,102</Mono>,
    ],
  },
];

export const Agent2: React.FC = () => (
  <Slide
    sec="Agent tự quyết · phạm vi"
    page={21}
    src="Mục 5–9 tự kiểm bằng tệp/commit; “6 câu nghi hạ cấp + 4 câu đối chứng” và con số 1 485 ms trong bản nháp không tìm thấy trong repo nên đã bỏ"
  >
    <Reveal delay={0.05}>
      <H2>Năm quyết định về <span style={{ color: C.son }}>phạm vi và công cụ</span></H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 22 }}
      cols={[{ label: "#", width: 34 }, { label: "Quyết định", width: 300 }, { label: "Vì sao, và ai phải trả giá" }, { label: "Bằng chứng", width: 210 }]}
      rows={rows}
    />
  </Slide>
);
