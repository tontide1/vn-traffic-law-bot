import { H2, H3, Reveal, Slide } from "../design/parts";
import { C } from "../design/theme";

const ITEMS = [
  {
    h: "Gold chỉ có 95 câu",
    p: <>Nó không phủ định dev, nó <b>không đủ lực</b>: CI rộng gấp ~2,4 lần. Làm yếu: RQ4 ở N=10 (cận dưới −0,0246), và mọi so sánh theo tầng (12 câu địa chỉ, 30 câu L3) ⇒ chỉ nên đọc như mô tả, không phải kết luận.</>,
  },
  {
    h: "Jev là API đóng",
    p: <>Hai lượt cùng cấu hình: tập top-10 trùng 0,9204 nhưng <b>thứ tự</b> chỉ trùng 3,9 %. Làm yếu: MRR/nDCG của hàng Jev có thêm nguồn biến thiên mà R1/R2 (tất định) không có — và số của Jev không tái lập từng bit.</>,
  },
  {
    h: "RQ4 là đo truy hồi",
    p: <>Không đo câu trả lời, không đo panel trích dẫn. Làm yếu: “cây provision thắng ở N=10” <b>không</b> suy ra được “người dùng thấy câu trả lời tốt hơn” — 585 token mỗi mảnh còn đẩy chi phí sinh lên.</>,
  },
  {
    h: "Dev 255 câu là bộ tổng hợp",
    p: <>Sáu tệp agent tự soạn, <b>không phải</b> câu hỏi thật của người dùng. Làm yếu: mọi con số dev — kể cả con số chắc nhất — chỉ nói hệ thống đúng trên cách hỏi do chính người soạn bộ câu nghĩ ra.</>,
  },
];

export const Limit1: React.FC = () => (
  <Slide
    sec="Hạn chế · 1/2"
    page={18}
    src="ticket 05:126-140 · ticket 07:262, 270-277 · ticket 18:143-152 · ticket 18:41-45 (dev set)"
  >
    <Reveal delay={0.05}>
      <H2>Bốn chỗ làm yếu kết luận, không phải chỗ để vá bằng cách nói khéo</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "64px 44px", marginTop: 34 }}>
      {ITEMS.map((it, i) => (
        <Reveal
          key={it.h}
          delay={0.3 + i * 0.16}
          style={{ borderTop: `1px solid ${i < 2 ? C.rule : C.hair}`, paddingTop: 15 }}
        >
          <H3>{it.h}</H3>
          <p style={{ margin: "12px 0 0", fontSize: 17, lineHeight: 1.55, color: C.muted }}>{it.p}</p>
        </Reveal>
      ))}
    </div>
  </Slide>
);
