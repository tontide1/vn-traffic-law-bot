import type { CSSProperties, ReactNode } from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, FONT, GUTTER, MONO } from "./theme";

const RISE = Easing.bezier(0.2, 0.7, 0.12, 1);

/** Khối nội dung trồi lên + mờ dần. `delay` tính bằng giây. */
export const Reveal: React.FC<{
  delay?: number;
  children: ReactNode;
  style?: CSSProperties;
}> = ({ delay = 0, children, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const start = delay * fps;
  const end = start + 0.42 * fps;
  return (
    <div
      style={{
        opacity: interpolate(frame, [start, end], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }),
        translate: interpolate(frame, [start, end], ["0px 7px", "0px 0px"], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: RISE,
        }),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

export const Son: React.FC<{ children: ReactNode }> = ({ children }) => (
  <span style={{ color: C.son }}>{children}</span>
);

export const Mono: React.FC<{ children: ReactNode; size?: number }> = ({ children, size = 13 }) => (
  <span style={{ fontFamily: MONO, fontSize: size }}>{children}</span>
);

export const H2: React.FC<{ children: ReactNode; size?: number; maxWidth?: CSSProperties["maxWidth"] }> = ({
  children,
  size = 46,
  maxWidth,
}) => (
  <h2
    style={{
      fontFamily: FONT,
      fontWeight: 600,
      fontSize: size,
      lineHeight: 1.12,
      letterSpacing: "-0.015em",
      margin: 0,
      maxWidth,
      textWrap: "balance",
    }}
  >
    {children}
  </h2>
);

export const H3: React.FC<{ children: ReactNode; style?: CSSProperties }> = ({ children, style }) => (
  <h3 style={{ fontFamily: FONT, fontWeight: 600, fontSize: 22, lineHeight: 1.25, margin: 0, ...style }}>
    {children}
  </h3>
);

export const Lbl: React.FC<{ children: ReactNode; style?: CSSProperties }> = ({ children, style }) => (
  <p
    style={{
      fontSize: 12.5,
      letterSpacing: "0.07em",
      color: C.muted,
      textTransform: "uppercase",
      margin: 0,
      ...style,
    }}
  >
    {children}
  </p>
);

export const Lead: React.FC<{ children: ReactNode; style?: CSSProperties }> = ({ children, style }) => (
  <p style={{ fontSize: 22, lineHeight: 1.48, color: C.lead, margin: 0, ...style }}>{children}</p>
);

export const Note: React.FC<{ children: ReactNode; style?: CSSProperties }> = ({ children, style }) => (
  <p style={{ fontSize: 15, lineHeight: 1.46, color: C.muted, margin: 0, ...style }}>{children}</p>
);

/** Con số lớn, căn số học (tabular) — khối "chỉ số" bên phải các slide kết quả. */
export const Big: React.FC<{ children: ReactNode; size?: number; style?: CSSProperties }> = ({
  children,
  size = 50,
  style,
}) => (
  <p
    style={{
      fontFamily: FONT,
      fontWeight: 500,
      fontVariantNumeric: "tabular-nums",
      letterSpacing: "-0.02em",
      lineHeight: 1,
      fontSize: size,
      margin: 0,
      ...style,
    }}
  >
    {children}
  </p>
);

/** Khối có đường kẻ trên — nhịp phân mục của bộ slide gốc. */
export const Card: React.FC<{
  children: ReactNode;
  delay?: number;
  style?: CSSProperties;
  dashed?: boolean;
}> = ({ children, delay = 0, style, dashed }) => (
  <Reveal
    delay={delay}
    style={{
      borderTop: `1px solid ${dashed ? C.hair : C.rule}`,
      paddingTop: 13,
      ...style,
    }}
  >
    {children}
  </Reveal>
);

export type Col = { label?: ReactNode; width?: number; num?: boolean };
export type Row = { cells: ReactNode[]; key?: boolean };

export const Tbl: React.FC<{
  cols: Col[];
  rows: Row[];
  size?: number;
  delay?: number;
  dense?: boolean;
  style?: CSSProperties;
}> = ({ cols, rows, size = 16, delay = 0, dense = false, style }) => (
  <Reveal delay={delay} style={style}>
    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: size }}>
      <thead>
        <tr>
          {cols.map((c, i) => (
            <th
              key={i}
              style={{
                textAlign: c.num ? "right" : "left",
                fontWeight: 500,
                fontSize: 12.5,
                letterSpacing: "0.05em",
                color: C.muted,
                padding: "0 10px 9px 0",
                borderBottom: `1.5px solid ${C.rule}`,
                verticalAlign: "bottom",
                width: c.width,
                whiteSpace: "nowrap",
              }}
            >
              {c.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((r, ri) => (
          <tr key={ri} style={{ background: r.key ? C.deep : undefined }}>
            {r.cells.map((cell, ci) => {
              const last = ci === cols.length - 1;
              const num = cols[ci]?.num;
              return (
                <td
                  key={ci}
                  style={{
                    padding: dense ? "4px 8px 4px 0" : "10px 10px 10px 0",
                    paddingRight: num && last ? 0 : num ? 14 : dense ? 8 : 10,
                    borderBottom: ri === rows.length - 1 ? "none" : `1px solid ${C.hair}`,
                    verticalAlign: "baseline",
                    textAlign: num ? "right" : "left",
                    fontVariantNumeric: num ? "tabular-nums" : undefined,
                  }}
                >
                  {cell}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  </Reveal>
);

export const Den: React.FC<{ children: ReactNode }> = ({ children }) => (
  <span style={{ color: C.muted, fontSize: 12, marginLeft: 3 }}>{children}</span>
);

export const Kbd: React.FC<{ children: ReactNode }> = ({ children }) => (
  <span
    style={{
      fontFamily: MONO,
      fontSize: 11.5,
      border: `1px solid ${C.rule}`,
      borderRadius: 3,
      padding: "1px 5px",
    }}
  >
    {children}
  </span>
);

/**
 * Khung một slide: rail trên, body, foot dưới. `bare` cho bìa (không rail/foot).
 */
export const Slide: React.FC<{
  sec?: string;
  page?: number;
  src?: ReactNode;
  bare?: boolean;
  children: ReactNode;
}> = ({ sec, page, src, bare, children }) => {
  if (bare) {
    return (
      <AbsoluteFill style={{ backgroundColor: C.paper, color: C.ink, fontFamily: FONT }}>
        <div style={{ padding: `0 ${GUTTER}px`, display: "flex", flexDirection: "column", height: "100%" }}>
          {children}
        </div>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ backgroundColor: C.paper, color: C.ink, fontFamily: FONT }}>
      <div style={{ display: "grid", gridTemplateRows: "auto 1fr auto", width: "100%", height: "100%" }}>
        <header
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            margin: `26px ${GUTTER}px 0`,
            paddingBottom: 9,
            borderBottom: `1px solid ${C.hair}`,
            fontSize: 12,
            letterSpacing: "0.03em",
            color: C.muted,
          }}
        >
          <span>traffic-law-chatbot · 06/11/2026</span>
          <span style={{ color: C.ink }}>{sec}</span>
        </header>
        <div style={{ padding: `30px ${GUTTER}px 0`, minHeight: 0 }}>{children}</div>
        <footer
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            margin: `0 ${GUTTER}px`,
            padding: "10px 0 22px",
            borderTop: `1px solid ${C.hair}`,
            fontSize: 11.5,
            color: C.muted,
          }}
        >
          <span
            style={{
              fontFamily: MONO,
              letterSpacing: "-0.01em",
              paddingRight: 28,
              whiteSpace: "nowrap",
              overflow: "hidden",
              textOverflow: "ellipsis",
              maxWidth: 940,
            }}
          >
            {src}
          </span>
          <span style={{ fontVariantNumeric: "tabular-nums", letterSpacing: "0.06em", whiteSpace: "nowrap" }}>
            {page !== undefined ? `${String(page).padStart(2, "0")} / 24` : null}
          </span>
        </footer>
      </div>
    </AbsoluteFill>
  );
};
