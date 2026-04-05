# Docker デプロイ実装プラン

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Django バックエンド + Astro フロントエンドを docker compose 1コマンドで起動・デプロイできるようにする

**Architecture:** nginx コンテナが静的ファイルを配信しつつ `/api/` を gunicorn コンテナへリバースプロキシする2サービス構成。`docker-compose.yml`（本番ベース）+ `docker-compose.override.yml`（ローカル開発用差分）パターンを採用。

**Tech Stack:** Python 3.12 / uv / gunicorn / Django 5.2、Node 22 / bun / Astro、nginx:alpine、Docker Compose v5

---

## ファイルマップ

| ファイル | 種別 | 役割 |
|---|---|---|
| `backend/hero_pj/settings/prod.py` | Modify | `STATIC_ROOT` と SQLite パスを追加 |
| `backend/Dockerfile` | Create | uv + gunicorn の本番イメージ |
| `backend/.dockerignore` | Create | `.venv` や `__pycache__` をビルドから除外 |
| `frontend/nginx.conf` | Create | 静的配信 + `/api/` プロキシ |
| `frontend/Dockerfile` | Create | bun build → nginx のマルチステージビルド |
| `frontend/.dockerignore` | Create | `node_modules` や `.astro` をビルドから除外 |
| `docker-compose.yml` | Create | 本番ベース設定 |
| `docker-compose.override.yml` | Create | ローカル開発用差分（ホットリロード） |
| `.env.example` | Create | 環境変数テンプレート |

---

## Task 1: prod.py の更新

**Files:**
- Modify: `backend/hero_pj/settings/prod.py`

- [ ] **Step 1: `prod.py` を書き換える**

`backend/hero_pj/settings/prod.py` を以下の内容に置き換える:

```python
from pathlib import Path

from .base import *  # noqa: F403

DEBUG = False

STATIC_ROOT = BASE_DIR / "staticfiles"  # noqa: F405

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path("/app/data/db.sqlite3"),
    }
}
```

- [ ] **Step 2: 構文チェック**

```bash
cd backend && uv run python -c "from hero_pj.settings.prod import *" --settings=hero_pj.settings.prod
```

エラーが出ないことを確認。

- [ ] **Step 3: コミット**

```bash
git add backend/hero_pj/settings/prod.py
git commit -m "feat: update prod settings for Docker (STATIC_ROOT, SQLite path)"
```

---

## Task 2: backend/.dockerignore と Dockerfile

**Files:**
- Create: `backend/.dockerignore`
- Create: `backend/Dockerfile`

- [ ] **Step 1: `.dockerignore` を作成する**

`backend/.dockerignore`:

```
.venv
__pycache__
*.pyc
*.pyo
.pytest_cache
.ruff_cache
.mypy_cache
db.sqlite3
staticfiles
.env
```

- [ ] **Step 2: `Dockerfile` を作成する**

`backend/Dockerfile`:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# uv をインストール
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 依存ファイルを先にコピーしてキャッシュを活かす
COPY pyproject.toml uv.lock ./

# 本番依存のみインストール（dev グループを除外）
RUN uv sync --frozen --no-dev

# ソースをコピー
COPY . .

# 静的ファイルを収集（SECRET_KEY はビルド時のダミー値）
RUN SECRET_KEY=build-only uv run python manage.py collectstatic --noinput --settings=hero_pj.settings.prod

CMD ["uv", "run", "gunicorn", "hero_pj.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2"]
```

- [ ] **Step 3: ビルドできることを確認**

```bash
docker build -t wariate-backend ./backend
```

期待: `Successfully built ...` または `=> exporting to image` が出ること。

- [ ] **Step 4: コミット**

```bash
git add backend/Dockerfile backend/.dockerignore
git commit -m "feat: add backend Dockerfile with uv and gunicorn"
```

---

## Task 3: frontend/nginx.conf と Dockerfile

**Files:**
- Create: `frontend/nginx.conf`
- Create: `frontend/Dockerfile`
- Create: `frontend/.dockerignore`

- [ ] **Step 1: `nginx.conf` を作成する**

`frontend/nginx.conf`:

```nginx
server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

- [ ] **Step 2: `.dockerignore` を作成する**

`frontend/.dockerignore`:

```
node_modules
.astro
dist
.env
```

- [ ] **Step 3: `Dockerfile` を作成する**

`frontend/Dockerfile`:

```dockerfile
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
```

- [ ] **Step 4: ビルドできることを確認**

```bash
docker build -t wariate-frontend ./frontend
```

期待: `Successfully built ...` または `=> exporting to image` が出ること。

- [ ] **Step 5: コミット**

```bash
git add frontend/nginx.conf frontend/Dockerfile frontend/.dockerignore
git commit -m "feat: add frontend Dockerfile (multi-stage bun+nginx) and nginx.conf"
```

---

## Task 4: docker-compose.yml（本番ベース）

**Files:**
- Create: `docker-compose.yml`

- [ ] **Step 1: `docker-compose.yml` を作成する**

リポジトリルート `docker-compose.yml`:

```yaml
services:
  backend:
    build: ./backend
    env_file: .env
    volumes:
      - sqlite_data:/app/data
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  sqlite_data:
```

- [ ] **Step 2: 構文チェック**

```bash
docker compose -f docker-compose.yml config --quiet
```

期待: エラーなし（警告のみ許容）。

- [ ] **Step 3: コミット**

```bash
git add docker-compose.yml
git commit -m "feat: add docker-compose.yml for production"
```

---

## Task 5: docker-compose.override.yml（ローカル開発）と .env.example

**Files:**
- Create: `docker-compose.override.yml`
- Create: `.env.example`

- [ ] **Step 1: `.env.example` を作成する**

リポジトリルート `.env.example`:

```
SECRET_KEY=change-me-to-a-long-random-string
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost
```

- [ ] **Step 2: `docker-compose.override.yml` を作成する**

リポジトリルート `docker-compose.override.yml`:

```yaml
services:
  backend:
    command: >
      uv run python manage.py runserver 0.0.0.0:8000
      --settings=hero_pj.settings.dev
    volumes:
      - ./backend:/app
      - /app/.venv
      - sqlite_data:/app/data
    ports:
      - "8000:8000"
    environment:
      SECRET_KEY: dev-secret-key-not-for-production
      ALLOWED_HOSTS: "localhost,127.0.0.1"
      CORS_ALLOWED_ORIGINS: "http://localhost:4321"

  frontend:
    build:
      context: ./frontend
      target: builder
    command: bun run dev --host 0.0.0.0
    ports:
      - "4321:4321"
    volumes:
      - ./frontend:/app
      - /app/node_modules
```

> **Note:** `dev` 環境では `env_file` の代わりに `environment` を直接指定しているため `.env` ファイルは不要。

- [ ] **Step 3: 構文チェック**

```bash
docker compose config --quiet
```

期待: override が自動マージされてエラーなし。

- [ ] **Step 4: `.env.example` を `.gitignore` に `.env` が含まれているか確認**

```bash
grep -n "^\.env$" .gitignore || echo "NOT FOUND - 追加が必要"
```

含まれていなければ `.gitignore` に追加:

```
.env
```

- [ ] **Step 5: コミット**

```bash
git add docker-compose.override.yml .env.example .gitignore
git commit -m "feat: add docker-compose.override.yml for local dev and .env.example"
```

---

## Task 6: ローカル開発動作確認

**Files:** なし（確認のみ）

- [ ] **Step 1: `docker compose up` で起動**

```bash
docker compose up --build
```

期待: 以下のログが流れること:
- `backend` コンテナで `Starting development server at http://0.0.0.0:8000/`
- `frontend` コンテナで `astro  v6.x  ready in ...ms`（または `Local: http://0.0.0.0:4321/`）

- [ ] **Step 2: マイグレーションを実行**

別ターミナルで:

```bash
docker compose exec backend uv run python manage.py migrate --settings=hero_pj.settings.dev
```

期待: `Applying ... OK` が出ること。

- [ ] **Step 3: フロントエンドにアクセス**

ブラウザで `http://localhost:4321` を開く。ログイン画面が表示されること。

- [ ] **Step 4: API 疎通確認**

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/token/ -X POST -d "username=x&password=x"
```

期待: `200` または `400`（認証エラーで OK、エンドポイントが応答していること）。

- [ ] **Step 5: 停止**

```bash
docker compose down
```

---

## Task 7: 本番ビルド動作確認

**Files:** なし（確認のみ）

- [ ] **Step 1: `.env` ファイルを作成**

```bash
cp .env.example .env
```

`.env` を編集して `SECRET_KEY` を任意のランダム文字列に変更（最低50文字推奨）。例:

```
SECRET_KEY=my-production-secret-key-change-this-value-please-12345
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost
```

- [ ] **Step 2: 本番設定でビルド・起動**

```bash
docker compose -f docker-compose.yml build
docker compose -f docker-compose.yml up -d
```

期待: 両コンテナが起動して `docker compose ps` で `running` 表示。

- [ ] **Step 3: マイグレーションを実行**

```bash
docker compose -f docker-compose.yml exec backend \
  uv run python manage.py migrate --settings=hero_pj.settings.prod
```

期待: `Applying ... OK` が出ること。

- [ ] **Step 4: 本番フロントエンドにアクセス**

ブラウザで `http://localhost` を開く。Astroでビルドされたログイン画面が表示されること。

- [ ] **Step 5: API プロキシ確認**

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost/api/token/ -X POST -d "username=x&password=x"
```

期待: `200` または `400`（nginx 経由で backend へ届いていること）。

- [ ] **Step 6: 停止**

```bash
docker compose -f docker-compose.yml down
```

- [ ] **Step 7: `.env` を `.gitignore` に追加されているか最終確認**

```bash
git status
```

`.env` が `Untracked files` に表示されないこと（gitignore されていること）を確認。

- [ ] **Step 8: 最終コミット（README 更新）**

`README.md` にデプロイ手順を追記（任意）した上でコミット:

```bash
git add -A
git commit -m "chore: verify Docker deployment setup complete"
```
