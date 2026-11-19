import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { AdminApp } from "./AdminApp";
// Dùng chung entry CSS với chat (token màu, font, vài lớp như `.bg-dot-grid`, `.sidebar-brand`),
// không có bản sao riêng: sửa CSS của chat là đổi luôn giao diện quản trị.
import "../index.css";

createRoot(document.getElementById("root")!).render(<StrictMode><AdminApp /></StrictMode>);
