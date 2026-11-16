# syntax=docker/dockerfile:1.7
# Image web (vé p8/05): build SPA rồi serve bằng nginx. Cấu hình nginx (`deploy/nginx.conf`)
# được mount từ compose, không bake vào image, để sửa timeout SSE không phải build lại.
#
# Hai đích build từ **cùng** tầng `build` (vé p9/06): `chat` phục vụ `dist`, `admin` phục vụ
# `dist-admin` (base `/admin/`). Compose dựng mỗi service bằng `target` riêng nên image chat
# không mang asset quản trị.
FROM node:24-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . ./
# `npm run build` = tsc --noEmit + vite build (chat) + vite build --mode admin (dist-admin).
RUN npm run build

FROM nginx:1.29-alpine AS chat
COPY --from=build /app/dist /usr/share/nginx/html

FROM nginx:1.29-alpine AS admin
COPY --from=build /app/dist-admin /usr/share/nginx/html
