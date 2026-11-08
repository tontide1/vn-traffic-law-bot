import { H2, Mono, Reveal, Row, Slide, Tbl } from "../design/parts";
import { C } from "../design/theme";

const muted = { color: C.muted } as const;

const rows: Row[] = [
  {
    cells: [
      "1",
      <span>Định nghĩa lại “cổng mốc” cho rc=20: trùng từng bit <b>trên mọi khoá chung</b>, khoá thêm phải đúng là khối <Mono size={12}>@0.5</Mono> và bằng bản X=1,0</span>,
      <span style={muted}>Đòi hai tệp có cùng tập khoá thì chỉ pass được bằng cách chạy lại lưới đã đăng ký. Cổng lỏng hơn = một quyết định về điều gì được coi là “tái lập”</span>,
      <Mono size={12}>HANDOFF.md:194-206</Mono>,
    ],
  },
  {
    cells: [
      "2",
      <span>Chọn mốc Δ = <Mono size={12}>b2rj</Mono> rc=20; <b>không</b> dùng tệp <Mono size={12}>b2r1</Mono>/<Mono size={12}>b2r2</Mono> làm mốc</span>,
      <span style={muted}>Nếu lấy R1 làm mốc thì mọi Δ của hàng Jev đọc khác hẳn; chọn mốc là chọn câu chuyện</span>,
      <Mono size={12}>ticket 07:78-80</Mono>,
    ],
  },
  {
    cells: [
      "3",
      <span>Chặn trần tiền theo <b>số lượt tối đa (5)</b> thay vì tin phép cộng chi phí</span>,
      <span style={muted}>Khoá chi phí trả <Mono size={12}>None</Mono> khi mọi câu hạ cấp ⇒ trần theo số là bảo đảm cấu trúc, không phụ thuộc máy đo</span>,
      <Mono size={12}>ticket 07:150-160</Mono>,
    ],
  },
  {
    cells: [
      "4",
      <span>Nâng trần lượt đo từ <b>$0,60</b> lên <b>$0,65</b></span>,
      <span style={muted}>Vẫn trong $0,67 đã duyệt; để chừa chỗ cho đúng <b>một</b> lần chạy lại. Lần thứ ba phải báo lại</span>,
      <Mono size={12}>HANDOFF.md:289 → :296</Mono>,
    ],
  },
];

export const Agent1: React.FC = () => (
  <Slide
    sec="Agent tự quyết · cách đo"
    page={20}
    src="Đã tự kiểm từng mục bằng tệp/commit — mục nào không kiểm được đã bỏ khỏi bộ slide này"
  >
    <Reveal delay={0.05}>
      <H2>Bốn quyết định về <span style={{ color: C.son }}>cách đo</span> — không hỏi</H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 22 }}
      cols={[{ label: "#", width: 34 }, { label: "Quyết định", width: 300 }, { label: "Vì sao, và nó đổi cái gì" }, { label: "Bằng chứng", width: 210 }]}
      rows={rows}
    />
  </Slide>
);
