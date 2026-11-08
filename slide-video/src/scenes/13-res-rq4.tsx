import { Den, H2, Lbl, Note, Reveal, Slide, Son, Tbl } from "../design/parts";
import { C } from "../design/theme";

export const ResRq4: React.FC = () => (
  <Slide
    sec="Kết quả · RQ4"
    page={13}
    src="ticket 04:260-276 (dev) · ticket 05:91-125 (gold) · ADR-0012, ADR-0021 · chỉ số: slide 04"
  >
    <Reveal delay={0.05}>
      <H2>Cùng số mảnh thì cây provision thắng — cùng số token thì hoà</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 46, marginTop: 22 }}>
      <div>
        <Reveal delay={0.3}>
          <Lbl style={{ marginBottom: 9 }}>Ngân sách 10 mảnh (N = 10)</Lbl>
        </Reveal>
        <Tbl
          delay={0.35}
          cols={[{ label: "" }, { label: "A0 cửa sổ trượt", num: true }, { label: "A3 cây provision", num: true }, { label: "Δ", num: true }]}
          rows={[
            { cells: [<span>dev <Den>255 câu</Den></span>, "0,4667", <b>0,6216</b>, <b><Son>+0,1549</Son></b>] },
            { cells: [<span>gold <Den>95 câu</Den></span>, "0,7000", <b>0,7632</b>, <span>+0,0632 <Den>CI chứa 0</Den></span>] },
          ]}
        />
        <Reveal delay={0.55}>
          <Note style={{ marginTop: 12 }}>
            dev: CI [+0,1039; +0,2118] p = 0,000 ⇒ có. gold: CI [−0,0246; +0,1421] p = 0,158 ⇒ <b>chưa đủ lực</b>. Ở
            Recall@5 thì gold xác nhận: +0,1105 [+0,0368; +0,1842].
          </Note>
        </Reveal>
      </div>
      <div>
        <Reveal delay={0.4}>
          <Lbl style={{ marginBottom: 9 }}>Cùng ~2.000 token (k_arm 12 so 5)</Lbl>
        </Reveal>
        <Tbl
          delay={0.45}
          cols={[{ label: "" }, { label: "A0 cửa sổ trượt", num: true }, { label: "A3 cây provision", num: true }, { label: "Δ", num: true }]}
          rows={[
            { cells: [<span>dev <Den>Recall@k</Den></span>, "0,4980", "0,4941", <span>−0,0039 <Den>p 0,906</Den></span>] },
            { cells: [<span>gold <Den>Recall@k</Den></span>, "0,7246", "0,7263", <span>+0,0018 <Den>p 0,930</Den></span>] },
          ]}
        />
        <Reveal delay={0.65}>
          <Note style={{ marginTop: 12 }}>
            Chênh lệch bằng 0 ở cả hai bộ ⇒ ưu thế ở N=10 đến từ <b>ngân sách token</b>: mỗi mảnh A3 mang 585 token so
            164 token của A0.
          </Note>
        </Reveal>
      </div>
    </div>
    <Reveal delay={0.85} style={{ marginTop: 24, paddingTop: 14, borderTop: `1px solid ${C.hair}` }}>
      <Note>
        Đây là đo <b>truy hồi</b>, không phải trả lời. Kết luận đúng là “chunking thô không mất Recall”, <b>không</b> phải
        “nên đổi sang chunking thô” — sản phẩm vẫn cần địa chỉ provision để trích dẫn.
      </Note>
    </Reveal>
  </Slide>
);
