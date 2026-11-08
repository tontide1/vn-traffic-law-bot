import { H2, Mono, Note, Reveal, Row, Slide, Tbl } from "../design/parts";
import { C } from "../design/theme";

const rows: Row[] = [
  { cells: [<span style={{ fontVariantNumeric: "tabular-nums" }}>00:03</span>, <span><Mono size={12}>544e5b8</Mono> chốt phiên trước</span>, <span style={{ color: C.muted }}>bảng RQ4 dev + gold đã có</span>, "$0"] },
  { cells: [<span style={{ fontVariantNumeric: "tabular-nums" }}>01:05</span>, <span><Mono size={12}>f6d3b7c</Mono> · <Mono size={12}>bb0d912</Mono></span>, <span style={{ color: C.muted }}>chốt “xong = có số + bảng”; đăng ký trước lưới K1</span>, "$0"] },
  { cells: [<span style={{ fontVariantNumeric: "tabular-nums" }}>01:06 → 06:38</span>, <span><b>Lưới K1</b> — 6 lượt, 5 h 33</span>, <span style={{ color: C.muted }}>điểm gối rc = 20; rerank cục bộ nên không tốn tiền</span>, "$0"] },
  { cells: [<span style={{ fontVariantNumeric: "tabular-nums" }}>11:49</span>, <span><Mono size={12}>9951460</Mono> backend RJ (Jev qua API)</span>, <span style={{ color: C.muted }}>biến thể rj/b2rj, hash giữ nguyên 7 hash cũ</span>, "$0"] },
  { cells: [<span style={{ fontVariantNumeric: "tabular-nums" }}>12:36</span>, <span><Mono size={12}>a735b80</Mono> đổi output công cụ đo</span>, <span style={{ color: C.muted }}>thêm khoá <Mono size={12}>jev</Mono> + <Mono size={12}>top10</Mono>; mặc định batch</span>, "$0,025"] },
  { cells: [<span style={{ fontVariantNumeric: "tabular-nums" }}>12:37 → 13:02</span>, <span><b>P6-07</b> — 4 lượt + 1 lượt bị loại</span>, <span style={{ color: C.muted }}>Jev rc = 10 / 20 / 35; lượt <Mono size={12}>rc20b</Mono> hạ cấp 7/255 ⇒ không dùng số</span>, "$0,486"] },
  { cells: [<span style={{ fontVariantNumeric: "tabular-nums" }}>13:16</span>, <span><Mono size={12}>957fbb7</Mono> RQ2 đóng</span>, <span style={{ color: C.muted }}>4 cấu hình trên cùng trục, RQ2 xong</span>, "—"] },
];

export const Day: React.FC = () => (
  <Slide sec="Đã làm gì trong ngày" page={10} src="HANDOFF.md:208-236,249-331 · git log 06/11 · ticket 07:222-235, 293">
    <Reveal delay={0.05}>
      <H2>Một ngày: hai lượt đo lớn, một backend mới</H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 24 }}
      cols={[{ label: "Giờ", width: 118 }, { label: "Việc", width: 285 }, { label: "Kết quả" }, { label: "Tiền", width: 120, num: true }]}
      rows={rows}
    />
    <Reveal delay={0.6}>
      <Note style={{ marginTop: 22 }}>
        Tổng chiều nay: <b style={{ fontVariantNumeric: "tabular-nums" }}>$0,511</b> trên trần{" "}
        <span style={{ fontVariantNumeric: "tabular-nums" }}>$0,65</span> (ngân sách đã duyệt $0,67). Không lượt nào bị
        ngắt; 6/6 hash khớp đăng ký trước.
      </Note>
    </Reveal>
  </Slide>
);
