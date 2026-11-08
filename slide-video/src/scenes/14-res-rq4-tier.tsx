import { Den, H2, Lbl, Mono, Note, Reveal, Slide, Son, Tbl } from "../design/parts";
import { C } from "../design/theme";

export const ResRq4Tier: React.FC = () => (
  <Slide
    sec="Kết quả · RQ4 · theo tầng"
    page={14}
    src="artifacts/p7/crossref-metrics.json · artifacts/p6-rq4-theo-tang/ket-qua.txt · ticket 05:163-228 · chỉ số: slide 04"
  >
    <Reveal delay={0.05}>
      <H2>Không mảnh nào bị cắt cụt — nên chênh lệch đến từ cách cắt</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "392px 1fr", gap: 46, marginTop: 22 }}>
      <div>
        <Reveal delay={0.3}>
          <Lbl style={{ marginBottom: 9 }}>Trần 512 token: không chặn ai</Lbl>
        </Reveal>
        <Tbl
          delay={0.35}
          cols={[{ label: "" }, { label: "p99", num: true }, { label: "dài nhất", num: true }, { label: "> 512", num: true }]}
          rows={[
            { cells: [<span>dev <Den>335 cặp câu × provision</Den></span>, "173", "185", <b>0</b>] },
            { cells: [<span>gold <Den>135 cặp</Den></span>, "204", "230", <b>0</b>] },
          ]}
        />
        <Reveal delay={0.55}>
          <Note style={{ marginTop: 12 }}>
            Đếm bằng <Mono size={12}>count_tokens</Mono> thật trên provision của gold. Không provision nào vượt trần ⇒ A2
            (cửa sổ 512) và A3 <b>không</b> mất chữ ⇒ mọi ΔRecall ở RQ4 là do <b>cách cắt</b>, không do bị cắt cụt.
          </Note>
        </Reveal>
      </div>
      <div>
        <Reveal delay={0.4}>
          <Lbl style={{ marginBottom: 9 }}>A3 trừ A0, cắt theo tầng câu hỏi · dev 255 câu</Lbl>
        </Reveal>
        <Tbl
          delay={0.45}
          cols={[{ label: "Tầng" }, { label: "n", num: true }, { label: "N = 10 mảnh", num: true }, { label: "Cùng ~2.000 token", num: true }]}
          rows={[
            { cells: [<span>L1 <Den>câu nêu Điều/Khoản</Den></span>, "39", <span><b><Son>+0,3590</Son></b> <Den>p 0,000</Den></span>, <span>+0,1282 <Den>p 0,118</Den></span>] },
            { cells: [<span>L4/compound <Den>nhiều ý một câu</Den></span>, "40", <span><b><Son>+0,2750</Son></b> <Den>p 0,000</Den></span>, <span>+0,1125 <Den>p 0,034</Den></span>] },
            { cells: [<span>L3/llm-ref <Den>câu tham chiếu chéo</Den></span>, "39", "trong nhiễu", <span>−0,1154 <Den>p 0,044</Den></span>] },
            { cells: [<span>L2/colloquial <Den>lời nói đời thường</Den></span>, "36", <span>−0,0833 <Den>p 0,230</Den></span>, <span>−0,1389 <Den>p 0,070</Den></span>] },
          ]}
        />
      </div>
    </div>
    <Reveal delay={0.8} style={{ marginTop: 22, paddingTop: 14, borderTop: `1px solid ${C.hair}` }}>
      <Note>
        Đọc theo tầng thì lợi thế ở N = 10 tập trung đúng vào hai tầng mà gold là Điều/Khoản lớn (L1, compound), và{" "}
        <b>gần như biến mất</b> khi so cùng token. Câu chữ đúng vẫn là: chunking thô <b>không mất</b> Recall —{" "}
        <b>không</b> phải “nên đổi sang chunking thô”.
      </Note>
    </Reveal>
    <Reveal delay={0.95} style={{ marginTop: 12 }}>
      <Note>
        <b>Trần cấu trúc</b> đo trên <b>335 cặp câu × provision</b> của dev và <b>135 cặp</b> của gold — không phải toàn
        kho. Con số <b>569/3 190 chunk</b> ở slide 16 là tỷ lệ <b>chunk</b> có tham chiếu đi ra (mẫu số = số chunk của
        A0, khớp collection Qdrant).
      </Note>
    </Reveal>
  </Slide>
);
