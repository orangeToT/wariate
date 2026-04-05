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
