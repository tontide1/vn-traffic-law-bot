import { defineConfig, type Plugin } from "vitest/config";
import react from "@vitejs/plugin-react";
import { existsSync, renameSync } from "node:fs";
import { resolve } from "node:path";

// Dev: /api → FastAPI (uvicorn --factory traffic_law_chatbot.api:create_app).
// Đổi đích bằng API_TARGET (vd. trỏ vào dev/mock-sse.mjs).
const target = process.env.API_TARGET ?? "http://127.0.0.1:8000";

// Cổng dev của lượt P9 (8080 là web của compose chính, 58080 của lượt khác).
const PORT = 58081;

/**
 * Ứng dụng quản trị được phục vụ ở gốc container quản trị (nginx ngoài bỏ tiền tố `/admin/`),
 * nên tệp vào phải tên `index.html` dù nguồn là `admin.html`.
 */
const adminIndexHtml = (): Plugin => {
  let outDir = "";
  return {
    name: "admin-index-html",
    apply: "build",
    enforce: "post",
    configResolved(config) {
      outDir = resolve(config.root, config.build.outDir);
    },
    closeBundle() {
      const emitted = resolve(outDir, "admin.html");
      if (existsSync(emitted)) renameSync(emitted, resolve(outDir, "index.html"));
    },
  };
};

export default defineConfig(({ command, mode }) => {
  const admin = mode === "admin";
  return {
    plugins: admin ? [react(), adminIndexHtml()] : [react()],
    // Bundle quản trị dùng base /admin/ (asset tải dưới /admin/assets/...); dev phục vụ admin.html ở gốc.
    base: admin && command === "build" ? "/admin/" : "/",
    build: admin
      ? { outDir: "dist-admin", emptyOutDir: true, rollupOptions: { input: "admin.html" } }
      : {},
    server: { port: PORT, strictPort: true, proxy: { "/api": { target, changeOrigin: false } } },
    test: { environment: "node", include: ["src/**/*.test.{ts,tsx}"] },
  };
});
