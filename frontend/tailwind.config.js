/** Token màu = biến CSS trong src/index.css (khớp docs/mockup/src/shell.css) → dark mode chỉ đổi biến. */
export default {
  content: ["./index.html", "./admin.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Be Vietnam Pro"', "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        brand: { 50: "var(--brand-50)", 100: "var(--brand-100)", 200: "var(--brand-200)", 400: "var(--brand-400)", 500: "var(--brand-500)", 600: "var(--brand-600)" },
        ink: { DEFAULT: "var(--ink)", soft: "var(--ink-soft)", mute: "var(--ink-mute)", faint: "var(--ink-faint)", ghost: "var(--ink-ghost)" },
        line: { DEFAULT: "var(--line)", 2: "var(--line-2)", 3: "var(--line-3)" },
        paper: "var(--paper)",
        surface: { DEFAULT: "var(--surface)", 2: "var(--surface-2)" },
      },
    },
  },
};
