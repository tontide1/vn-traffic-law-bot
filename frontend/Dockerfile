# syntax=docker/dockerfile:1.7
# Image web (vé p8/05): build SPA rồi serve bằng nginx. Cấu hình nginx (`deploy/nginx.conf`)
# được mount từ compose, không bake vào image, để sửa timeout SSE không phải build lại.
FROM node:24-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . ./
RUN npm run build

FROM nginx:1.29-alpine
COPY --from=build /app/dist /usr/share/nginx/html
