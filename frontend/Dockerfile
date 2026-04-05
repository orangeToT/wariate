# Stage 1: Astro ビルド
FROM node:22-slim AS builder

WORKDIR /app

# bun をインストール
RUN npm install -g bun

# 依存ファイルを先にコピー
COPY package.json bun.lock ./
RUN bun install --frozen-lockfile

# ソースをコピーしてビルド
COPY . .
RUN bun run build

# Stage 2: nginx で配信
FROM nginx:alpine AS runner

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
