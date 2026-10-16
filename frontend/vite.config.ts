import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Dev: /api → FastAPI (uvicorn --factory traffic_law_chatbot.api:create_app).
// Đổi đích bằng API_TARGET (vd. trỏ vào dev/mock-sse.mjs).
const target = process.env.API_TARGET ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": { target, changeOrigin: false } } },
  test: { environment: "node", include: ["src/**/*.test.{ts,tsx}"] },
});
