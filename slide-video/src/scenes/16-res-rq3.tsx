import { Den, H2, Lbl, Note, Reveal, Slide, Son, Tbl } from "../design/parts";
import { C } from "../design/theme";

export const ResRq3: React.FC = () => (
  <Slide
    sec="Kết quả · RQ3"
    page={16}
    src="docs/report/chuong-rq3.md:100-190, 270-293 · gold 100 câu, một lượt 31/10/2026"
  >
    <Reveal delay={0.05}>
      <H2>Cổng xoá được 4 con số sai — và chỉ 4</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 46, marginTop: 24 }}>
      <div>
        <Reveal delay={0.3}>
          <Lbl style={{ marginBottom: 9 }}>Cái cổng làm được (gold 100 câu)</Lbl>
        </Reveal>
        <Tbl
          delay={0.35}
          cols={[{ label: "" }, { label: "G0 không kiểm", num: true }, { label: "G1 có kiểm", num: true }]}
          rows={[
            {
              cells: [
                <span>Số nằm ngoài chunk được trích</span>,
                <span>0,025 <Den>4/159</Den></span>,
                <span><b><Son>0,000</Son></b> <Den>0/156</Den></span>,
              ],
            },
            { cells: [<span>Câu phải sinh lại</span>, "0/100", "2/100"] },
            { cells: [<span>Câu bị hạ thành “từ chối”</span>, "0/100", "0/100"] },
          ]}
        />
      </div>
      <div>
        <Reveal delay={0.4}>
          <Lbl style={{ marginBottom: 9 }}>Cái cổng <b>không</b> làm được</Lbl>
        </Reveal>
        <Tbl
          delay={0.45}
          cols={[{ label: "" }, { label: "G0", num: true }, { label: "G1", num: true }, { label: "Kết luận", num: true }]}
          rows={[
            {
              cells: [
                <span>Trích dẫn sai <Den>chấm 100/288 lượt ngoài nhánh, mức câu hỏi</Den></span>,
                "3,7 %",
                "6,5 %",
                <span style={{ color: C.muted }}>không giảm</span>,
              ],
            },
            {
              cells: [<span>Tỷ lệ số đúng <Den>28 câu gold có số</Den></span>, "0,637", "0,663", <span style={{ color: C.muted }}>p = 0,169</span>],
            },
            {
              cells: [<span>Câu đúng <b>hết</b> số</span>, "0,429", "0,536", <span style={{ color: C.muted }}>p = 0,085</span>],
            },
          ]}
        />
      </div>
    </div>
    <Reveal delay={0.8} style={{ marginTop: 26, paddingTop: 14, borderTop: `1px solid ${C.hair}` }}>
      <Note>
        Phần lớn “sai số” không phải model bịa: 13/14 câu sai hết số ở G1 là câu mà nhánh gold <b>không chứa con số nào</b>.
        Chỉ số “con số đúng” đang phản ánh chất lượng nhãn gold nhiều hơn chất lượng cổng kiểm.
      </Note>
    </Reveal>
  </Slide>
);
