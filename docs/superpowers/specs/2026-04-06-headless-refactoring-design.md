# ヘッドレス構成リファクタリング設計書

**日付:** 2026-04-06  
**対象リポジトリ:** wariate（当番割り当てアプリ）

---

## 概要

Django テンプレートベースのモノリス構成を、Django REST Framework（DRF）+ Astro（SSG）のヘッドレス構成に移行する。同時に既存のバグ修正・コード品質改善・テストカバレッジ向上を行う。

---

## 1. ディレクトリ構成

現在のルート直下の Django ファイル群を `backend/` に移動し、Astro プロジェクトを `frontend/` に配置するモノレポ構成とする。

```
wariate/
├── backend/
│   ├── hero_app/
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   ├── models/
│   │   ├── tasks/
│   │   ├── tests/
│   │   ├── migrations/
│   │   ├── admin.py
│   │   └── apps.py
│   ├── hero_pj/
│   │   └── settings/
│   ├── manage.py
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
│   ├── src/
│   │   ├── lib/
│   │   │   ├── api.ts
│   │   │   └── types.ts
│   │   ├── pages/
│   │   │   ├── index.astro
│   │   │   ├── login.astro
│   │   │   └── job-tables/
│   │   │       └── [id].astro
│   │   ├── components/
│   │   │   ├── JobTableList.tsx
│   │   │   ├── JobTableDetail.tsx
│   │   │   └── LoginForm.tsx
│   │   └── layouts/
│   │       └── Layout.astro
│   ├── astro.config.mjs
│   └── package.json
├── CLAUDE.md
├── .gitignore
└── README.md
```

---

## 2. バグ修正・コード品質改善

### バグ（動作に影響あり）

| ファイル | 問題 | 修正 |
|---|---|---|
| `tasks/assignment.py:22,35` | `Assignment(member=member_id)` — フィールド名誤り | `member_id=member_id` に修正 |
| `tasks/solve.py` | `get_assignment()` が `assignment.py` と重複、かつ同バグあり | `solve.py` の実装を削除し `assignment.py` のものを `import` して使う |
| `views.py:114` | `self.user.is_superuser` — CBV では `self.request.user` | `self.request.user.is_superuser` に修正 |
| `graph.py:57` | `Node.used = False` がクラス属性 — 全インスタンスで共有される | `field(default=False)` としてインスタンス属性に修正 |

### 品質改善

| ファイル | 問題 | 修正 |
|---|---|---|
| `tasks/utils.py:14` | `datetime(2025, 4, 1)` がハードコード | settings の `ASSIGNMENT_BASE_DATE: date` に外出し（例: `date(2025, 4, 1)`） |
| `tasks/solve.py:55` | `print(assignments)` が残存 | 削除（logging に置き換え） |
| `tasks/chouseisan.py:53` | `year=2025` がハードコード | `date.today().year` に変更 |
| `views.py:24-71` | `create_job_view` が未完成かつ未使用 | 削除 |
| `models/template.py` | コメントアウトのみ | 削除 |

---

## 3. DRF API 設計

### 追加パッケージ（backend）

```toml
djangorestframework
djangorestframework-simplejwt
django-cors-headers
```

### エンドポイント

```
POST   /api/token/                          # JWT トークン取得（ログイン）
POST   /api/token/refresh/                  # トークンリフレッシュ

GET    /api/job-tables/                     # JobTable 一覧
POST   /api/job-tables/                     # JobTable 作成
GET    /api/job-tables/{id}/                # JobTable 詳細（Job・Assignment・Availability を含む）
DELETE /api/job-tables/{id}/                # JobTable 削除

POST   /api/job-tables/{id}/solve/          # 割り当て実行
POST   /api/job-tables/{id}/assignments/reset/  # 割り当てリセット

GET    /api/members/                        # メンバー一覧
POST   /api/members/import/                 # メンバー一括インポート

POST   /api/chouseisan/import/              # Chouseisan から availability インポート
```

### 認証方針

- 全エンドポイントに `IsAuthenticated` を適用
- superuser は全 JobTable を参照可能、一般 manager は自グループのみ
- CORS は `CORS_ALLOWED_ORIGINS` で Astro 開発サーバー（`http://localhost:4321`）と本番 URL を許可

### `hero_app/api/` の責務

- `serializers.py`: JobTable, Job, Member, Availability, Assignment のシリアライザ
- `views.py`: ViewSet ベースのビュー
- `urls.py`: `DefaultRouter` で URL を自動生成

---

## 4. フロントエンド設計（Astro）

### レンダリング方針

SSG（静的生成）+ クライアントサイド fetch。動的操作は React island（`client:load`）で処理。

### 追加パッケージ（frontend）

```bash
bun add react react-dom @astrojs/react
```

### 認証フロー

1. `LoginForm.tsx` がログイン API を叩き JWT を `localStorage` に保存
2. `api.ts` が全リクエストに `Authorization: Bearer <token>` を自動付与
3. 未ログイン時はクライアントサイドで `/login` へリダイレクト

### 主要コンポーネント

| コンポーネント | 役割 |
|---|---|
| `LoginForm.tsx` | ログインフォーム（island） |
| `JobTableList.tsx` | JobTable 一覧・作成（island） |
| `JobTableDetail.tsx` | JobTable 詳細・solve 実行・割り当てリセット（island） |
| `api.ts` | fetch ラッパー（認証・エラー処理） |
| `types.ts` | Django モデルに対応する TypeScript 型定義 |

---

## 5. テスト戦略

### バックエンド

| テストファイル | 内容 |
|---|---|
| `tasks/test_build.py` | 既存を維持・拡張（SubJob あり・なし） |
| `tasks/test_solve.py` | 新規：グラフ構築〜Assignment 生成の E2E |
| `tasks/test_assignment.py` | 新規：`get_assignment()`・`delete_all_assignment()` |
| `tasks/test_chouseisan.py` | 新規：CSV パース・Availability 生成 |
| `api/test_views.py` | 新規：各エンドポイントの認証・レスポンス形式 |

### フロントエンド

今回のスコープ外。Astro/React のユニットテストは別フェーズで追加。

---

## 6. 実装フェーズ

1. **バグ修正・品質改善** — 既存コードのバグ修正と不要コード削除
2. **モノレポ再編** — `git mv` で `backend/` へ移動、パス参照を更新
3. **DRF + JWT 追加** — パッケージ追加・`hero_app/api/` 実装・settings 更新
4. **Django テンプレートビュー削除** — DRF 化完了後に `views.py` の旧ビューを削除
5. **Astro フロントエンド実装** — `api.ts`・型定義・pages・components 実装
6. **テスト追加** — 新規テストファイルの作成
