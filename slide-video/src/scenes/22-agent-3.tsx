import { H2, Mono, Note, Reveal, Row, Slide, Tbl } from "../design/parts";
import { C } from "../design/theme";

const muted = { color: C.muted } as const;

const rows: Row[] = [
  {
    cells: [
      "10",
      <span>Cấm sửa <Mono size={12}>src/</Mono> trong lúc lưới 6 lượt đang chạy</span>,
      <span style={muted}>Mỗi lượt import code tại thời điểm nó bắt đầu; sửa giữa chừng thì các lượt sau chạy bản khác bản đã đăng ký</span>,
      <Mono size={12}>HANDOFF.md:190-192</Mono>,
    ],
  },
  {
    cells: [
      "11",
      <span>Sửa ticket + thêm <Mono size={12}>exact_order</Mono> <b>ngay trước</b> lượt chạy</span>,
      <span style={muted}>Commit 12:36:54, lượt đầu chạy 12:37:34. Đúng là “ghi trước khi có số”, nhưng nội dung đăng ký thay đổi sát giờ chạy — người đọc phải biết</span>,
      <Mono size={12}>a735b80 · ticket 07:130-140</Mono>,
    ],
  },
  {
    cells: [
      "12",
      <span>Tự tính thêm <b>3 so sánh không đăng ký trước</b> (RJ so không-rerank, so R1, so R2)</span>,
      <span style={muted}>Cả ba nay đều có số trong repo (so với R2 ghi bổ sung 06/11); không đi qua cổng đăng ký trước ⇒ là <b>phân tích hậu định</b>, phải đọc kèm nhãn đó</span>,
      <Mono size={12}>ticket 07:185 vs 307-321</Mono>,
    ],
  },
  {
    cells: [
      "13",
      <span>dev tự chọn <Mono size={12}>per_chunk</Mono> làm mặc định <b>trước</b> khi có probe (sau đổi sang <Mono size={12}>batch</Mono>)</span>,
      <span style={muted}>Nếu không probe, hoá đơn ước ~$1,1 thay vì $0,45 và 28 request/câu. Chọn mode còn <b>không trung tính</b>: top-10 trùng nhau chỉ 0,72</span>,
      <Mono size={12}>9951460 · HANDOFF.md:242-247</Mono>,
    ],
  },
];

export const Agent3: React.FC = () => (
  <Slide
    sec="Agent tự quyết · quy trình"
    page={22}
    src="Mục 10–13 và dòng sai-sót tự kiểm bằng HANDOFF/ticket/commit; nguồn duy nhất cho mục 13 là hash per_chunk trong commit 9951460"
  >
    <Reveal delay={0.05}>
      <H2>Bốn quyết định về <span style={{ color: C.son }}>quy trình</span> — và một chỗ đã nói sai</H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 20 }}
      cols={[{ label: "#", width: 34 }, { label: "Quyết định", width: 300 }, { label: "Vì sao, và nó đổi cái gì" }, { label: "Bằng chứng", width: 210 }]}
      rows={rows}
    />
    <Reveal delay={0.7} style={{ marginTop: 22, paddingTop: 14, borderTop: `1px solid ${C.hair}` }}>
      <Note>
        <b>Một chỗ đã nói sai, đã sửa:</b> phát biểu “rc=10 thì Recall bất biến” là <b>sai</b>. Nó chỉ bất biến với{" "}
        <b>tập</b> và chỉ với câu một phần (215/255 câu lấy đúng 10 ứng viên đầu). 40 câu nhiều phần vẫn đổi tập vì{" "}
        <Mono size={12}>quota = 5</Mono> mỗi phần — nên ΔRecall ở rc=10 là hiệu ứng <em>tập ứng viên</em>, không phải
        chất lượng xếp hạng. <Mono size={12}>ticket 07:274-280</Mono>
      </Note>
    </Reveal>
  </Slide>
);
