# Docker デプロイ設計

Date: 2026-04-06

## 概要

waritate アプリ（Django バックエンド + Astro フロントエンド）を Docker Compose でデプロイできるようにする。ローカル開発環境と本番環境の両方に対応する。

## アーキテクチャ

### サービス構成（2サービス）

```
[ブラウザ]
    │
    ▼
[frontend コンテナ: nginx :80]
  ├── /          → Astro ビルド済み静的ファイルを配信
  └── /api/      → backend コンテナ (gunicorn :8000) へプロキシ
    │
    ▼
[backend コンテナ: Django + gunicorn]
  └── SQLite: Dockerボリューム (sqlite_data) で永続化
```

- nginx が唯一の外部公開ポート（80番）
- backend は外部に直接露出しない
- SQLite はボリューム永続化（`sqlite_data`）

## ファイル構成

```
wariate/
├── docker-compose.yml          # 本番ベース設定
├── docker-compose.override.yml # ローカル開発用差分（自動読み込み）
├── .env.example                # 環境変数テンプレート
├── backend/
│   ├── Dockerfile              # uv + gunicorn
│   └── hero_pj/settings/
│       └── prod.py             # STATIC_ROOT 等を追記
└── frontend/
    ├── Dockerfile              # bun build → nginx マルチステージ
    └── nginx.conf              # 静的配信 + /api/ プロキシ
```

## 各ファイルの設計

### `backend/Dockerfile`

- ベースイメージ: `python:3.12-slim`
- `uv` をインストールしてパッケージ管理
- `collectstatic` をビルドステップで実行
- 本番コマンド: `gunicorn hero_pj.wsgi:application --bind 0.0.0.0:8000`

### `frontend/Dockerfile`

マルチステージビルド:
1. **builder ステージ**: `node:22-slim` + bun で `bun run build`
2. **runner ステージ**: `nginx:alpine` に静的ファイルをコピー

### `frontend/nginx.conf`

- `/` → Astro の `dist/` を `root` として配信（`try_files $uri $uri/ /index.html`）
- `/api/` → `http://backend:8000` へリバースプロキシ

### `docker-compose.yml`（本番ベース）

```yaml
services:
  backend:
    build: ./backend
    command: gunicorn hero_pj.wsgi:application --bind 0.0.0.0:8000
    env_file: .env
    volumes:
      - sqlite_data:/app/data
  frontend:
    build: ./frontend
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  sqlite_data:
```

### `docker-compose.override.yml`（ローカル開発）

```yaml
services:
  backend:
    command: uv run python manage.py runserver 0.0.0.0:8000 --settings=hero_pj.settings.dev
    volumes:
      - ./backend:/app
      - sqlite_data:/app/data
  frontend:
    build:
      context: ./frontend
      target: builder
    command: bun run dev --host
    ports:
      - "4321:4321"
    volumes:
      - ./frontend:/app
      - /app/node_modules
```

### `backend/hero_pj/settings/prod.py`

追記内容:
- `DEBUG = False`
- `STATIC_ROOT = BASE_DIR / "staticfiles"`
- `DATABASES["default"]["NAME"] = Path("/app/data/db.sqlite3")`

### `.env.example`

```
SECRET_KEY=change-me
ALLOWED_HOSTS=localhost,your-domain.com
CORS_ALLOWED_ORIGINS=http://localhost,https://your-domain.com
```

## 起動フロー

### ローカル開発

```bash
docker compose up
# backend: runserver（ホットリロード、ソースマウント）
# frontend: bun run dev（ホットリロード、ソースマウント）
```

### 本番デプロイ

```bash
cp .env.example .env          # 環境変数を編集
git pull
docker compose -f docker-compose.yml build
docker compose -f docker-compose.yml up -d
docker compose -f docker-compose.yml exec backend \
  uv run python manage.py migrate --settings=hero_pj.settings.prod
```

### 初回のみ

```bash
docker compose -f docker-compose.yml exec backend \
  uv run python manage.py createsuperuser --settings=hero_pj.settings.prod
```

## 対象外（スコープ外）

- HTTPS / SSL 終端（Certbot 等）: 別途対応
- CI/CD パイプライン
- PostgreSQL への移行
