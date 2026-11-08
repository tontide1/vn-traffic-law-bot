import { loadFont } from "@remotion/google-fonts/BeVietnamPro";

// Be Vietnam Pro chỉ có 9 bậc; bộ slide gốc dùng 400/500/600/700 + italic 400.
const { fontFamily } = loadFont("normal", {
  weights: ["400", "500", "600", "700"],
  subsets: ["latin", "vietnamese"],
});
const { fontFamily: fontFamilyItalic } = loadFont("italic", {
  weights: ["400"],
  subsets: ["latin", "vietnamese"],
});

export const C = {
  paper: "#F5F1E8",
  deep: "#EDE7DA",
  ink: "#1A1917",
  muted: "#6A6456",
  son: "#A32E1F",
  hair: "#D8D0BF",
  rule: "#B9B09C",
  lead: "#2B2925",
} as const;

export const FONT = `${fontFamily}, system-ui, sans-serif`;
export const FONT_ITALIC = fontFamilyItalic;
export const MONO = 'ui-monospace, "Liberation Mono", monospace';

export const W = 1280;
export const H = 720;
export const GUTTER = 72;
