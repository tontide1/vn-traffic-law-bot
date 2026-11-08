import { H2, H3, Mono, Note, Reveal, Slide } from "../design/parts";
import { C } from "../design/theme";

const ITEMS = [
  { h: <>Probe trước khi chốt mode</>, p: <>4 shape request, trần $0,05 duyệt cho lượt này — trong khi kế hoạch ghi &lt; $0,005. Thực chi $0,02499. <Mono size={12}>HANDOFF.md:249-256</Mono></> },
  { h: <>Mode <Mono size={12}>batch</Mono></>, p: <>Chốt sau probe: rẻ 44 %, 1,4 so 28 request/câu. <Mono size={12}>HANDOFF.md:267-272</Mono></> },
  { h: <>Đổi lưới RQ2 sang <Mono size={12}>rc</Mono> {"{10, 20, 35}"}</>, p: <>Thay lưới hybrid pool 20/50/100, vì đo đã chứng minh mở pool không mua Recall. <Mono size={12}>HANDOFF.md:275-289</Mono></> },
  { h: <>Ngân sách $0,67</>, p: <>Duyệt trên cơ sở số dư OpenRouter &gt; $2,5 — agent <b>chưa</b> tự kiểm số dư. <Mono size={12}>TODO.md:104-106</Mono></> },
  { h: <>“Xong RQ” = có số + bảng</>, p: <>Chương viết sau freeze, không chặn đóng RQ. Kéo theo: tạo <Mono size={12}>TODO.md</Mono> và sửa <Mono size={12}>PLAN.md</Mono>. <Mono size={12}>f6d3b7c</Mono></> },
  { h: <>Giữ đủ 6 điểm lưới, không cắt rc=50</>, p: <>rc=50 là đầu mút bão hoà — trả lời đúng câu “chấm thêm có mua được Recall không”. <Mono size={12}>HANDOFF.md:146-152</Mono></> },
];

export const Approved: React.FC = () => (
  <Slide
    sec="Ranh giới · đã hỏi"
    page={23}
    src="Sáu mục này đều có ghi “chủ dự án duyệt/chốt” trong HANDOFF hoặc TODO — khác với 13 mục ở slide 19-21"
  >
    <Reveal delay={0.05}>
      <H2>Những gì <b>đã</b> hỏi và được duyệt — để thấy ranh giới</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "24px 46px", marginTop: 28 }}>
      {ITEMS.map((it, i) => (
        <Reveal
          key={i}
          delay={0.28 + i * 0.11}
          style={{ borderTop: `1px solid ${i < 2 ? C.rule : C.rule}`, paddingTop: 12 }}
        >
          <H3>{it.h}</H3>
          <Note style={{ marginTop: 6 }}>{it.p}</Note>
        </Reveal>
      ))}
    </div>
  </Slide>
);
