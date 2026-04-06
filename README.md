# wariate（割り当て）

Django + Astro によるシフト当番割り当てアプリ。

## 起動方法

### ローカル開発

```bash
docker compose up
```

- フロントエンド: http://localhost:4321
- バックエンド API: http://localhost:8000

初回のみマイグレーションが必要:

```bash
docker compose exec backend uv run python manage.py migrate --settings=hero_pj.settings.dev
docker compose exec backend uv run python manage.py createsuperuser --settings=hero_pj.settings.dev
```

### 本番デプロイ

**初回セットアップ:**

```bash
cp .env.example .env
# .env を編集して SECRET_KEY などを設定
```

**起動:**

```bash
docker compose -f docker-compose.yml build
docker compose -f docker-compose.yml up -d
docker compose -f docker-compose.yml exec backend \
  uv run python manage.py migrate --settings=hero_pj.settings.prod
```

**初回のみ管理者ユーザー作成:**

```bash
docker compose -f docker-compose.yml exec backend \
  uv run python manage.py createsuperuser --settings=hero_pj.settings.prod
```

- フロントエンド: http://localhost（ポート 80）

### 停止

```bash
docker compose down          # ローカル
docker compose -f docker-compose.yml down  # 本番
```

## 環境変数（本番）

`.env.example` を参照。

| 変数名 | 説明 |
|---|---|
| `SECRET_KEY` | Django シークレットキー（50文字以上推奨） |
| `ALLOWED_HOSTS` | 許可するホスト名（カンマ区切り） |
| `CORS_ALLOWED_ORIGINS` | フロントエンドの URL（カンマ区切り） |

## 開発コマンド（Docker なし）

```bash
cd backend

# 開発サーバー
uv run python manage.py runserver --settings=hero_pj.settings.dev

# テスト
uv run python manage.py test hero_app.tests --settings=hero_pj.settings.test

# マイグレーション作成
uv run python manage.py makemigrations --settings=hero_pj.settings.dev
```
