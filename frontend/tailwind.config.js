/** Token màu = biến CSS trong src/index.css (khớp docs/mockup/src/shell.css) → dark mode chỉ đổi biến. */
export default {
  darkMode: ["selector", '[data-theme="dark"]'],
  content: ["./index.html", "./admin.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        brand: { 50: "var(--brand-50)", 100: "var(--brand-100)", 200: "var(--brand-200)", 400: "var(--brand-400)", 500: "var(--brand-500)", 600: "var(--brand-600)", 700: "var(--brand-700)" },
        ink: { DEFAULT: "var(--ink)", body: "var(--ink-body)", soft: "var(--ink-soft)", mute: "var(--ink-mute)", faint: "var(--ink-faint)", ghost: "var(--ink-ghost)" },
        line: { DEFAULT: "var(--line)", 2: "var(--line-2)", 3: "var(--line-3)" },
        paper: "var(--paper)",
        surface: { DEFAULT: "var(--surface)", 2: "var(--surface-2)" },
        mark: "var(--mark-bg)",
        ok: "var(--ok)",
        err: { DEFAULT: "var(--err)", bg: "var(--err-bg)" },
        warn: { bg: "var(--warn-bg)", line: "var(--warn-line)", title: "var(--warn-title)", text: "var(--warn-text)" },
        st: { answer: "var(--st-answer)", warning: "var(--st-warning)", refusal: "var(--st-refusal)", "xa-giao": "var(--st-xa-giao)", error: "var(--st-error)", budget: "var(--st-budget)" },
      },
    },
  },
};
