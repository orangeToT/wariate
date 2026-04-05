# ヘッドレス構成リファクタリング実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Django テンプレートベースのモノリスを DRF + JWT バックエンド / Astro SSG フロントエンドのヘッドレス構成に移行し、既存バグを修正してテストカバレッジを高める。

**Architecture:** バグ修正 → モノレポ再編 → DRF API 追加 → 旧ビュー削除 → テスト追加 → Astro フロントエンド実装の順に進める。各フェーズ独立して動作確認可能。

**Tech Stack:** Python 3.12 / Django 5.2 / uv / djangorestframework / djangorestframework-simplejwt / django-cors-headers / Astro / React / TypeScript / bun

---

## ファイルマップ

### 修正対象（既存）
- `hero_app/tasks/graph.py` — `Node.used` をインスタンス属性に修正
- `hero_app/tasks/assignment.py` — `member=member_id` バグ修正
- `hero_app/tasks/solve.py` — 重複 `get_assignment` 削除、`print` 削除
- `hero_app/tasks/utils.py` — ハードコード日付を settings 参照に変更
- `hero_app/tasks/chouseisan.py` — ハードコード年を動的に変更
- `hero_app/views.py` — `self.user` バグ修正、未完成ビュー削除
- `hero_pj/settings/base.py` — `ASSIGNMENT_BASE_DATE`・DRF・JWT・CORS 設定追加
- `hero_pj/settings/test.py` — in-memory DB・PRIORITY 設定追加
- `hero_pj/urls.py` — `/api/` ルート追加
- `.pre-commit-config.yaml` — `cd backend &&` プレフィックス追加
- `CLAUDE.md` — コマンドパスを `backend/` 対応に更新

### 削除対象
- `hero_app/models/template.py`
- `hero_app/views.py` の `create_job_view`・コメントアウトコード（DRF 移行後は Django テンプレートビュー全体を削除）
- `hero_app/forms.py`（DRF 移行後に削除）
- `hero_app/urls.py`（DRF 移行後に `api/urls.py` に集約）

### 新規作成（バックエンド）
- `backend/hero_app/api/__init__.py`
- `backend/hero_app/api/serializers.py` — JobTable・Job・Member・Availability・Assignment シリアライザ
- `backend/hero_app/api/views.py` — ViewSet + カスタムアクション
- `backend/hero_app/api/urls.py` — DefaultRouter
- `backend/hero_app/tests/api/__init__.py`
- `backend/hero_app/tests/api/test_views.py` — API エンドポイントテスト
- `backend/hero_app/tests/tasks/test_solve.py` — solve E2E テスト
- `backend/hero_app/tests/tasks/test_assignment.py` — get_assignment / delete_all_assignment テスト
- `backend/hero_app/tests/tasks/test_chouseisan.py` — CSV パーステスト

### 新規作成（フロントエンド）
- `frontend/src/lib/types.ts` — Django モデルに対応する TypeScript 型
- `frontend/src/lib/api.ts` — fetch ラッパー
- `frontend/src/layouts/Layout.astro` — 共通レイアウト
- `frontend/src/pages/index.astro` — ホーム
- `frontend/src/pages/login.astro` — ログイン
- `frontend/src/pages/job-tables/[id].astro` — JobTable 詳細
- `frontend/src/components/LoginForm.tsx` — ログインフォーム island
- `frontend/src/components/JobTableList.tsx` — 一覧 island
- `frontend/src/components/JobTableDetail.tsx` — 詳細・操作 island

---

## Phase 1: バグ修正・品質改善

### Task 1: Node.used クラス属性バグを修正

**Files:**
- Modify: `hero_app/tasks/graph.py`
- Test: `hero_app/tests/assignment/test_build.py`

- [ ] **Step 1: 既存テストがパスすることを確認（ベースライン）**

```bash
uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 2: クラス属性共有バグを露出する失敗テストを追加**

`hero_app/tests/assignment/test_build.py` の `BuildTests` クラスに追加：

```python
def test_node_used_is_instance_attribute(self):
    """Node.used がインスタンス間で共有されないことを確認"""
    from hero_app.tasks.graph import Node
    node1 = Node()
    node2 = Node()
    node1.used = True
    self.assertFalse(node2.used)
```

- [ ] **Step 3: テストを実行して失敗することを確認**

```bash
uv run python manage.py test hero_app.tests.assignment.test_build.BuildTests.test_node_used_is_instance_attribute --settings=hero_pj.settings.test
```
Expected: FAIL（`node2.used` が `True` になっている）

- [ ] **Step 4: graph.py の Node クラスを修正**

`hero_app/tasks/graph.py` の `Node` dataclass を以下に変更：

```python
@dataclass
class Node:
    dist: Cost = field(default_factory=Cost.inf)
    pot: Cost = None
    nexts: list[Edge] = field(default_factory=list)
    used: bool = field(default=False)
    prev: Edge = None

    def append(self, edge: Edge):
        self.nexts.append(edge)

    def __lt__(self, node: Node):
        return self.dist < node.dist
```

- [ ] **Step 5: テストを実行してパスすることを確認**

```bash
uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 6: コミット**

```bash
git add hero_app/tasks/graph.py hero_app/tests/assignment/test_build.py
git commit -m "fix: make Node.used an instance attribute to prevent shared state"
```

---

### Task 2: Assignment member_id バグ修正 + solve.py の重複コード削除

**Files:**
- Modify: `hero_app/tasks/assignment.py`
- Modify: `hero_app/tasks/solve.py`
- Test: (新規テストは Task 11 で追加)

- [ ] **Step 1: assignment.py のバグを修正**

`hero_app/tasks/assignment.py` を以下に書き換え：

```python
import logging
from .graph import Graph, StartNode, DayNode, SubJobNode, JobNode
from ..models import Assignment, JobTable

logger = logging.getLogger(__name__)


def get_assignment(graph: Graph):
    assignments: list[Assignment] = []
    start: StartNode = graph.nodes[0]
    for member_id, member in start.member_nodes.items():
        for edge_MtoD in member.nexts:
            if isinstance(edge_MtoD.node_to, DayNode) and edge_MtoD.cap == 0:
                day = edge_MtoD.node_to
                for edge_DtoJSJ in day.nexts:
                    if isinstance(edge_DtoJSJ.node_to, JobNode) and edge_DtoJSJ.cap == 0:
                        job = edge_DtoJSJ.node_to
                        assignments.append(
                            Assignment(job_id=job.job_id, member_id=member_id)
                        )
                    elif isinstance(edge_DtoJSJ.node_to, SubJobNode) and edge_DtoJSJ.cap == 0:
                        sub_job = edge_DtoJSJ.node_to
                        for edge_SJtoJ in sub_job.nexts:
                            if isinstance(edge_SJtoJ.node_to, JobNode) and edge_SJtoJ.cap == 0:
                                job = edge_SJtoJ.node_to
                                assignments.append(
                                    Assignment(job_id=job.job_id, member_id=member_id)
                                )
    logger.info("Creating %d assignments", len(assignments))
    Assignment.objects.bulk_create(assignments)


def delete_all_assignment(table_id: str):
    job_table = JobTable.objects.get(id=table_id)
    for job in job_table.job.all():
        job.assignment.all().delete()
```

- [ ] **Step 2: solve.py の重複実装を削除し assignment.py をインポート**

`hero_app/tasks/solve.py` を以下に書き換え：

```python
import logging
from .mincostflow import mincostflow
from .build import GraphManager
from .graph import Graph, StartNode, DayNode, SubJobNode, JobNode, EndNode
from .assignment import get_assignment
from ..models import Assignment

logger = logging.getLogger(__name__)


def solve(table_id: str):
    gm = GraphManager(table_id=table_id)
    gm.build_graph()
    graph = gm.graph
    flow, _ = mincostflow(graph, get_required_flow(graph.nodes[1]))
    if flow == 0:
        get_assignment(graph)
        return True
    else:
        return False


def get_required_flow(end: EndNode):
    return sum(map(lambda x: x.require, end.job_nodes.values()))
```

- [ ] **Step 3: 既存テストがパスすることを確認**

```bash
uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 4: コミット**

```bash
git add hero_app/tasks/assignment.py hero_app/tasks/solve.py
git commit -m "fix: correct member_id field name in Assignment, remove duplicate get_assignment"
```

---

### Task 3: views.py バグ修正・未完成コード削除

**Files:**
- Modify: `hero_app/views.py`

- [ ] **Step 1: views.py を修正**

`hero_app/views.py` を以下に書き換え（`create_job_view` とコメントアウトコードを削除、`self.user` バグ修正）：

```python
from django.shortcuts import render, redirect
from django.views.generic import (
    ListView,
    DetailView,
    TemplateView,
    FormView,
)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Prefetch


from .models import JobTable, Member, Job
from .forms import MemberImportForm
from .tasks.chouseisan import normalize_member
from .tasks.solve import solve
from .tasks.assignment import delete_all_assignment


class HomeView(TemplateView):
    template_name = "hero_app/home.html"


class ManagerJobTableListView(LoginRequiredMixin, ListView):
    template_name = "hero_app/manager_job_table_list.html"
    ordering = "-start_date"

    def get_queryset(self):
        if self.request.user.is_superuser:
            return JobTable.objects.all()
        return JobTable.objects.filter(
            group=self.request.user.group, department=self.request.user.department
        )


class ManagerJobTableDetailView(LoginRequiredMixin, DetailView):
    queryset = JobTable.objects.prefetch_related(
        Prefetch(
            "job",
            queryset=Job.objects.prefetch_related(
                "assignment__member", "availability__member"
            ).order_by("start_datetime"),
        ),
    )
    template_name = "hero_app/manager_job_table_detail.html"

    def post(self, request, *args, **kwargs):
        table_id = request.POST.get("table_id")
        delete_all_assignment(table_id)
        solve(table_id)
        return redirect("hero_app:manager_job_table_detail", pk=table_id)


class MemberImportView(LoginRequiredMixin, FormView):
    form_class = MemberImportForm
    template_name = "hero_app/member_import.html"

    def form_valid(self, form):
        names = form.cleaned_data["name_list"]
        for name in names.splitlines():
            name = normalize_member(name)
            if name:
                Member.objects.get_or_create(name=name, group=self.request.user.group)
        return redirect("hero_app:home")


class ChouseisanImportView(LoginRequiredMixin, TemplateView):
    template_name = "hero_app/chouseisan_import.html"

    def post(self, request):
        from .tasks.chouseisan import import_availability

        url_hash = request.POST.get("url")
        url = f"https://chouseisan.com/schedule/List/createCsv?h={url_hash}"
        import_availability(url, request.user.id)
        return redirect("hero_app:home")
```

- [ ] **Step 2: テストを実行して既存テストがパスすることを確認**

```bash
uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 3: コミット**

```bash
git add hero_app/views.py
git commit -m "fix: use self.request.user in CBV, remove unfinished create_job_view"
```

---

### Task 4: ハードコード定数の外出し・死んだファイル削除

**Files:**
- Modify: `hero_app/tasks/utils.py`
- Modify: `hero_app/tasks/chouseisan.py`
- Modify: `hero_pj/settings/base.py`
- Delete: `hero_app/models/template.py`

- [ ] **Step 1: settings/base.py に ASSIGNMENT_BASE_DATE を追加**

`hero_pj/settings/base.py` の先頭 `import os` の直後に追加：

```python
from datetime import date
```

続けて末尾の `PRIORITY = (...)` の後ろに追加：

```python
# 累計割当数の集計開始日
ASSIGNMENT_BASE_DATE: date = date(2025, 4, 1)
```

- [ ] **Step 2: utils.py を更新**

`hero_app/tasks/utils.py` を以下に書き換え：

```python
from django.conf import settings
from django.utils.timezone import make_aware
from datetime import datetime

from hero_app.models.assignment import Member, ExtraAssignmentCount


def get_priority():
    return settings.PRIORITY


def get_member_count(member_id: int) -> int:
    member = Member.objects.get(id=member_id)
    base_dt = make_aware(
        datetime.combine(settings.ASSIGNMENT_BASE_DATE, datetime.min.time())
    )
    return (
        member.assignment.filter(job__start_datetime__gte=base_dt).count()
        + ExtraAssignmentCount.objects.get_or_create(member=member)[0].extra_count
    )
```

- [ ] **Step 3: chouseisan.py のハードコード年を修正**

`hero_app/tasks/chouseisan.py` の `import_availability` 内の Job 作成部分を修正：

```python
        job_obj = Job.objects.create(
            job_table=jt,
            name=job,
            start_datetime=make_aware(
                datetime.strptime(remove_day_of_week(job), "%m/%d %H:%M〜").replace(
                    year=date.today().year
                )
            ),
            required_member_count=1,
        )
```

- [ ] **Step 4: template.py を削除**

```bash
git rm hero_app/models/template.py
```

- [ ] **Step 5: テストを実行**

```bash
uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 6: コミット**

```bash
git add hero_pj/settings/base.py hero_app/tasks/utils.py hero_app/tasks/chouseisan.py
git commit -m "fix: externalize hardcoded dates to settings, remove dead template.py"
```

---

## Phase 2: モノレポ再編

### Task 5: backend/ ディレクトリに移動

**Files:**
- 移動: `hero_app/`, `hero_pj/`, `manage.py`, `pyproject.toml`, `uv.lock`, `utils/` → `backend/`
- Modify: `.pre-commit-config.yaml`
- Modify: `CLAUDE.md`

- [ ] **Step 1: backend/ ディレクトリを作成し、ファイルを移動**

```bash
mkdir backend
git mv hero_app backend/hero_app
git mv hero_pj backend/hero_pj
git mv manage.py backend/manage.py
git mv pyproject.toml backend/pyproject.toml
git mv uv.lock backend/uv.lock
git mv utils backend/utils
```

- [ ] **Step 2: settings/base.py の BASE_DIR を確認・修正**

`backend/hero_pj/settings/base.py` の `BASE_DIR` は以下のままで OK（`backend/` を指す）：

```python
BASE_DIR = Path(__file__).resolve().parent.parent.parent
# backend/hero_pj/settings/base.py → .parent = settings/ → .parent = hero_pj/ → .parent = backend/
```

- [ ] **Step 3: .pre-commit-config.yaml を更新**

`.pre-commit-config.yaml` を以下に書き換え：

```yaml
repos:
  - repo: local
    hooks:
      - id: ruff-check
        name: ruff-check
        entry: bash -c 'cd backend && uv run ruff check --force-exclude --fix'
        language: system
        types_or: [python, pyi]
        require_serial: true
        minimum_pre_commit_version: 2.9.0
      - id: ruff-format
        name: ruff-format
        entry: bash -c 'cd backend && uv run ruff format --force-exclude'
        language: system
        types_or: [python, pyi]
        require_serial: true
        minimum_pre_commit_version: 2.9.0
```

- [ ] **Step 4: CLAUDE.md を更新**

`CLAUDE.md` のコマンドセクションを以下に書き換え：

```markdown
## Commands

All commands use `uv run` as the package manager. Run from `backend/`.

```bash
# Run dev server
cd backend && uv run python manage.py runserver --settings=hero_pj.settings.dev

# Run tests
cd backend && uv run python manage.py test --settings=hero_pj.settings.test

# Run a single test module
cd backend && uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test

# Lint and format
cd backend && uv run ruff check --fix
cd backend && uv run ruff format

# Migrations
cd backend && uv run python manage.py makemigrations --settings=hero_pj.settings.dev
cd backend && uv run python manage.py migrate --settings=hero_pj.settings.dev

# Django shell
cd backend && uv run python manage.py shell_ --settings=hero_pj.settings.dev
```
```

- [ ] **Step 5: テストを実行して移行後も動作することを確認**

```bash
cd backend && uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 6: コミット**

```bash
git add .pre-commit-config.yaml CLAUDE.md
git commit -m "refactor: reorganize into monorepo with backend/ and frontend/"
```

---

## Phase 3: DRF + JWT API 実装

### Task 6: パッケージ追加・設定更新

**Files:**
- Modify: `backend/pyproject.toml`
- Modify: `backend/hero_pj/settings/base.py`
- Modify: `backend/hero_pj/settings/test.py`

- [ ] **Step 1: pyproject.toml に DRF 関連パッケージを追加**

`backend/pyproject.toml` の `dependencies` を以下に更新：

```toml
dependencies = [
    "django>=5.2.7",
    "djangorestframework>=3.16.0",
    "djangorestframework-simplejwt>=5.5.0",
    "django-cors-headers>=4.7.0",
    "factory-boy>=3.3.3",
    "gunicorn>=23.0.0",
    "python-dotenv>=1.2.1",
    "requests>=2.32.5",
]
```

- [ ] **Step 2: パッケージをインストール**

```bash
cd backend && uv sync
```
Expected: Resolved ... packages, no errors

- [ ] **Step 3: settings/base.py を更新**

`backend/hero_pj/settings/base.py` の `INSTALLED_APPS` を更新し、DRF/CORS/JWT 設定を末尾に追加：

```python
# INSTALLED_APPS
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "hero_app",
]

# MIDDLEWARE の "django.middleware.common.CommonMiddleware" の前に corsheaders を追加
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
```

`base.py` 末尾の `PRIORITY` の後ろに追加：

```python
from datetime import timedelta

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

CORS_ALLOWED_ORIGINS = os.getenv(
    "CORS_ALLOWED_ORIGINS", "http://localhost:4321"
).split(",")
```

- [ ] **Step 4: settings/test.py を更新**

`backend/hero_pj/settings/test.py` を以下に書き換え：

```python
# ruff: noqa: F403, F405
from .base import *

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
```

- [ ] **Step 5: テストを実行して設定が壊れていないことを確認**

```bash
cd backend && uv run python manage.py test hero_app.tests.assignment.test_build --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 6: コミット**

```bash
git add backend/pyproject.toml backend/uv.lock backend/hero_pj/settings/base.py backend/hero_pj/settings/test.py
git commit -m "feat: add DRF, SimpleJWT, django-cors-headers packages and settings"
```

---

### Task 7: API シリアライザ作成

**Files:**
- Create: `backend/hero_app/api/__init__.py`
- Create: `backend/hero_app/api/serializers.py`

- [ ] **Step 1: api パッケージを作成**

```bash
mkdir backend/hero_app/api
touch backend/hero_app/api/__init__.py
```

- [ ] **Step 2: serializers.py を作成**

`backend/hero_app/api/serializers.py` を作成：

```python
from rest_framework import serializers
from hero_app.models.assignment import (
    Member,
    JobTable,
    Job,
    Availability,
    Assignment,
)
from hero_app.models.user import Group, Department


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["id", "name"]


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name"]


class MemberSerializer(serializers.ModelSerializer):
    group = GroupSerializer(read_only=True)

    class Meta:
        model = Member
        fields = ["id", "name", "group"]


class AssignmentSerializer(serializers.ModelSerializer):
    member = MemberSerializer(read_only=True)

    class Meta:
        model = Assignment
        fields = ["id", "member", "assigned_at"]


class AvailabilitySerializer(serializers.ModelSerializer):
    member = MemberSerializer(read_only=True)

    class Meta:
        model = Availability
        fields = ["id", "member", "status"]


class JobSerializer(serializers.ModelSerializer):
    assignments = AssignmentSerializer(source="assignment", many=True, read_only=True)
    availabilities = AvailabilitySerializer(
        source="availability", many=True, read_only=True
    )

    class Meta:
        model = Job
        fields = [
            "id",
            "name",
            "required_member_count",
            "start_datetime",
            "end_datetime",
            "sub_job",
            "assignments",
            "availabilities",
        ]


class JobTableSerializer(serializers.ModelSerializer):
    jobs = JobSerializer(source="job", many=True, read_only=True)

    class Meta:
        model = JobTable
        fields = [
            "id",
            "name",
            "start_date",
            "end_date",
            "is_active",
            "group",
            "department",
            "jobs",
        ]


class JobTableCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobTable
        fields = ["name", "start_date", "end_date", "is_active", "group", "department"]
```

- [ ] **Step 3: Django が設定エラーなく起動することを確認**

```bash
cd backend && uv run python manage.py check --settings=hero_pj.settings.test
```
Expected: System check identified no issues (0 silenced).

- [ ] **Step 4: コミット**

```bash
git add backend/hero_app/api/
git commit -m "feat: add DRF serializers for JobTable, Job, Member, Availability, Assignment"
```

---

### Task 8: API ビュー・URL 作成

**Files:**
- Create: `backend/hero_app/api/views.py`
- Create: `backend/hero_app/api/urls.py`
- Modify: `backend/hero_pj/urls.py`

- [ ] **Step 1: api/views.py を作成**

`backend/hero_app/api/views.py` を作成：

```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from hero_app.models.assignment import JobTable, Member
from hero_app.tasks.solve import solve
from hero_app.tasks.assignment import delete_all_assignment
from hero_app.tasks.chouseisan import import_availability, normalize_member
from .serializers import (
    JobTableSerializer,
    JobTableCreateSerializer,
    MemberSerializer,
)


class JobTableViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return JobTableCreateSerializer
        return JobTableSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return JobTable.objects.prefetch_related("job__assignment__member", "job__availability__member").order_by("-start_date")
        return JobTable.objects.filter(
            group=user.group, department=user.department
        ).prefetch_related("job__assignment__member", "job__availability__member").order_by("-start_date")

    @action(detail=True, methods=["post"])
    def solve(self, request, pk=None):
        table = self.get_object()
        success = solve(str(table.id))
        if success:
            return Response({"status": "solved"})
        return Response({"status": "unsolvable"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"], url_path="assignments/reset")
    def reset_assignments(self, request, pk=None):
        table = self.get_object()
        delete_all_assignment(str(table.id))
        return Response({"status": "reset"})


class MemberViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = MemberSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Member.objects.all()
        return Member.objects.filter(group=user.group)

    @action(detail=False, methods=["post"])
    def import_members(self, request):
        name_list = request.data.get("name_list", "")
        created = []
        for name in name_list.splitlines():
            name = normalize_member(name)
            if name:
                obj, _ = Member.objects.get_or_create(
                    name=name, group=request.user.group
                )
                created.append(obj)
        serializer = MemberSerializer(created, many=True)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ChouseisanImportView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        url_hash = request.data.get("url_hash")
        if not url_hash:
            return Response(
                {"error": "url_hash is required"}, status=status.HTTP_400_BAD_REQUEST
            )
        url = f"https://chouseisan.com/schedule/List/createCsv?h={url_hash}"
        success = import_availability(url, str(request.user.id))
        if success:
            return Response({"status": "imported"})
        return Response(
            {"status": "failed"}, status=status.HTTP_502_BAD_GATEWAY
        )
```

- [ ] **Step 2: api/urls.py を作成**

`backend/hero_app/api/urls.py` を作成：

```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

router = DefaultRouter()
router.register(r"job-tables", views.JobTableViewSet, basename="job-table")
router.register(r"members", views.MemberViewSet, basename="member")

urlpatterns = [
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("chouseisan/import/", views.ChouseisanImportView.as_view(), name="chouseisan_import"),
    path("", include(router.urls)),
]
```

- [ ] **Step 3: hero_pj/urls.py を更新**

`backend/hero_pj/urls.py` を以下に書き換え：

```python
from django.contrib import admin
from django.urls import path, include
from django.conf import settings

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("hero_app.api.urls")),
    path("", include("hero_app.urls")),
]

if settings.DEBUG:
    from debug_toolbar.toolbar import debug_toolbar_urls
    urlpatterns += debug_toolbar_urls()
```

- [ ] **Step 4: Django チェック**

```bash
cd backend && uv run python manage.py check --settings=hero_pj.settings.test
```
Expected: System check identified no issues (0 silenced).

- [ ] **Step 5: コミット**

```bash
git add backend/hero_app/api/views.py backend/hero_app/api/urls.py backend/hero_pj/urls.py
git commit -m "feat: add DRF ViewSets and JWT auth endpoints"
```

---

### Task 9: API エンドポイントテスト

**Files:**
- Create: `backend/hero_app/tests/api/__init__.py`
- Create: `backend/hero_app/tests/api/test_views.py`

- [ ] **Step 1: api テストパッケージを作成**

```bash
mkdir backend/hero_app/tests/api
touch backend/hero_app/tests/api/__init__.py
```

- [ ] **Step 2: test_views.py を作成**

`backend/hero_app/tests/api/test_views.py` を作成：

```python
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from hero_app.tests.factories import (
    ManagerFactory,
    JobTableFactory,
    JobFactory,
    MemberFactory,
    AvailabilityFactory,
)
from hero_app.models.assignment import Availability


class JWTAuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = ManagerFactory(username="testuser")
        self.manager.set_password("testpass")
        self.manager.save()

    def test_obtain_token(self):
        res = self.client.post(
            "/api/token/",
            {"username": "testuser", "password": "testpass"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)

    def test_unauthenticated_request_returns_401(self):
        res = self.client.get("/api/job-tables/")
        self.assertEqual(res.status_code, 401)


class JobTableViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = ManagerFactory(username="manager1")
        self.manager.set_password("pass")
        self.manager.save()
        # JWT トークン取得
        res = self.client.post(
            "/api/token/",
            {"username": "manager1", "password": "pass"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        # 同じ group/department の JobTable を作成
        self.job_table = JobTableFactory(
            created_by=self.manager,
            group=self.manager.group,
            department=self.manager.department,
        )

    def test_list_returns_own_job_tables(self):
        res = self.client.get("/api/job-tables/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], str(self.job_table.id))

    def test_retrieve_includes_jobs(self):
        job = JobFactory(job_table=self.job_table, sub_job=None)
        res = self.client.get(f"/api/job-tables/{self.job_table.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["jobs"]), 1)
        self.assertEqual(res.data["jobs"][0]["id"], job.id)

    def test_solve_returns_solved(self):
        member = MemberFactory(group=self.job_table.group)
        job = JobFactory(job_table=self.job_table, sub_job=None, required_member_count=1)
        AvailabilityFactory(member=member, job=job, status=Availability.Status.CAN_WORK)

        res = self.client.post(f"/api/job-tables/{self.job_table.id}/solve/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "solved")

    def test_reset_assignments_returns_reset(self):
        res = self.client.post(f"/api/job-tables/{self.job_table.id}/assignments/reset/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "reset")

    def test_superuser_can_see_all_job_tables(self):
        superuser = ManagerFactory(username="super", is_superuser=True)
        superuser.set_password("superpass")
        superuser.save()
        token_res = self.client.post(
            "/api/token/",
            {"username": "super", "password": "superpass"},
            format="json",
        )
        super_client = APIClient()
        super_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_res.data['access']}")
        res = super_client.get("/api/job-tables/")
        self.assertEqual(res.status_code, 200)
        ids = [item["id"] for item in res.data]
        self.assertIn(str(self.job_table.id), ids)


class MemberViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = ManagerFactory(username="manager2")
        self.manager.set_password("pass")
        self.manager.save()
        res = self.client.post(
            "/api/token/",
            {"username": "manager2", "password": "pass"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_list_returns_members_in_same_group(self):
        member = MemberFactory(group=self.manager.group)
        MemberFactory()  # 別グループ
        res = self.client.get("/api/members/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], member.id)

    def test_import_members_creates_members(self):
        res = self.client.post(
            "/api/members/import_members/",
            {"name_list": "田中太郎\n佐藤花子"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(res.data), 2)
```

- [ ] **Step 3: テストを実行**

```bash
cd backend && uv run python manage.py test hero_app.tests.api --settings=hero_pj.settings.test
```
Expected: OK (全テストパス)

- [ ] **Step 4: コミット**

```bash
git add backend/hero_app/tests/api/
git commit -m "test: add API endpoint tests for JWT auth, JobTable, and Member"
```

---

### Task 10: Django テンプレートビュー削除

**Files:**
- Modify: `backend/hero_app/views.py` (ほぼ空に)
- Modify: `backend/hero_app/urls.py`
- Delete: `backend/hero_app/forms.py`

- [ ] **Step 1: views.py を API のみ残して削除（空ファイルにする）**

`backend/hero_app/views.py` を以下に書き換え：

```python
# Views are served via DRF API in hero_app/api/
```

- [ ] **Step 2: forms.py を削除**

```bash
git rm backend/hero_app/forms.py
```

- [ ] **Step 3: urls.py をログイン/ログアウトのみ残す（今後 JWT で不要になるが移行期として残す）**

`backend/hero_app/urls.py` を以下に書き換え：

```python
from django.urls import path
from django.contrib.auth import views as auth_views

app_name = "hero_app"

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
```

- [ ] **Step 4: テストを実行**

```bash
cd backend && uv run python manage.py test hero_app.tests --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 5: コミット**

```bash
git add backend/hero_app/views.py backend/hero_app/urls.py
git commit -m "refactor: remove Django template views and forms, keep JWT API only"
```

---

## Phase 4: タスクレベルテスト追加

### Task 11: solve / assignment / chouseisan のテスト追加

**Files:**
- Create: `backend/hero_app/tests/tasks/__init__.py`
- Create: `backend/hero_app/tests/tasks/test_solve.py`
- Create: `backend/hero_app/tests/tasks/test_assignment.py`
- Create: `backend/hero_app/tests/tasks/test_chouseisan.py`

- [ ] **Step 1: tasks テストパッケージを作成**

```bash
mkdir backend/hero_app/tests/tasks
touch backend/hero_app/tests/tasks/__init__.py
```

- [ ] **Step 2: test_solve.py を作成（solve の E2E テスト）**

`backend/hero_app/tests/tasks/test_solve.py` を作成：

```python
from django.test import TestCase
from hero_app.tasks.solve import solve
from hero_app.models.assignment import Assignment, Availability
from hero_app.tests.factories import (
    JobTableFactory,
    JobFactory,
    MemberFactory,
    AvailabilityFactory,
)


class SolveTests(TestCase):
    def test_solve_creates_assignments(self):
        """solve() が Assignment レコードを作成する"""
        job_table = JobTableFactory()
        member = MemberFactory(group=job_table.group)
        job = JobFactory(job_table=job_table, sub_job=None, required_member_count=1)
        AvailabilityFactory(member=member, job=job, status=Availability.Status.CAN_WORK)

        result = solve(str(job_table.id))

        self.assertTrue(result)
        self.assertEqual(Assignment.objects.filter(job=job).count(), 1)
        self.assertEqual(Assignment.objects.get(job=job).member, member)

    def test_solve_returns_false_when_no_available_members(self):
        """割り当て可能なメンバーがいない場合 False を返す"""
        job_table = JobTableFactory()
        JobFactory(job_table=job_table, sub_job=None, required_member_count=1)
        # Availability を作成しない

        result = solve(str(job_table.id))

        self.assertFalse(result)
        self.assertEqual(Assignment.objects.count(), 0)

    def test_solve_distributes_load_evenly(self):
        """複数メンバーがいる場合、割り当てが分散される"""
        job_table = JobTableFactory()
        members = MemberFactory.create_batch(3, group=job_table.group)
        jobs = JobFactory.create_batch(3, job_table=job_table, sub_job=None, required_member_count=1)
        for member in members:
            for job in jobs:
                AvailabilityFactory(member=member, job=job, status=Availability.Status.CAN_WORK)

        result = solve(str(job_table.id))

        self.assertTrue(result)
        self.assertEqual(Assignment.objects.count(), 3)
        # 各メンバーに 1 件ずつ割り当て
        for member in members:
            self.assertEqual(Assignment.objects.filter(member=member).count(), 1)
```

- [ ] **Step 3: test_assignment.py を作成**

`backend/hero_app/tests/tasks/test_assignment.py` を作成：

```python
from django.test import TestCase
from hero_app.tasks.assignment import delete_all_assignment
from hero_app.models.assignment import Assignment
from hero_app.tests.factories import (
    JobTableFactory,
    JobFactory,
    MemberFactory,
    AssignmentFactory,
)


class DeleteAllAssignmentTests(TestCase):
    def test_deletes_all_assignments_for_table(self):
        job_table = JobTableFactory()
        member = MemberFactory()
        job1 = JobFactory(job_table=job_table, sub_job=None)
        job2 = JobFactory(job_table=job_table, sub_job=None)
        AssignmentFactory(job=job1, member=member)
        AssignmentFactory(job=job2, member=MemberFactory())

        delete_all_assignment(str(job_table.id))

        self.assertEqual(Assignment.objects.filter(job__job_table=job_table).count(), 0)

    def test_does_not_delete_other_tables_assignments(self):
        job_table1 = JobTableFactory()
        job_table2 = JobTableFactory()
        job1 = JobFactory(job_table=job_table1, sub_job=None)
        job2 = JobFactory(job_table=job_table2, sub_job=None)
        AssignmentFactory(job=job1, member=MemberFactory())
        AssignmentFactory(job=job2, member=MemberFactory())

        delete_all_assignment(str(job_table1.id))

        self.assertEqual(Assignment.objects.filter(job__job_table=job_table1).count(), 0)
        self.assertEqual(Assignment.objects.filter(job__job_table=job_table2).count(), 1)
```

- [ ] **Step 4: test_chouseisan.py を作成**

`backend/hero_app/tests/tasks/test_chouseisan.py` を作成：

```python
from unittest.mock import patch, MagicMock
from django.test import TestCase
from hero_app.tasks.chouseisan import import_availability, normalize_member, remove_day_of_week
from hero_app.models.assignment import JobTable, Job, Availability
from hero_app.tests.factories import MemberFactory, ManagerFactory

SAMPLE_CSV = """タイトル,説明

,田中太郎,佐藤花子
04/01(火) 12:00〜,◯,△
04/01(火) 18:00〜,×,◯
,
"""


class NormalizeMemberTests(TestCase):
    def test_removes_fullwidth_space(self):
        self.assertEqual(normalize_member("田中　太郎"), "田中太郎")

    def test_removes_halfwidth_space(self):
        self.assertEqual(normalize_member("田中 太郎"), "田中太郎")

    def test_empty_string(self):
        self.assertEqual(normalize_member(""), "")


class RemoveDayOfWeekTests(TestCase):
    def test_removes_parenthesized_day(self):
        self.assertEqual(remove_day_of_week("04/01(火) 12:00〜"), "04/01 12:00〜")

    def test_no_parentheses(self):
        self.assertEqual(remove_day_of_week("04/01 12:00〜"), "04/01 12:00〜")


class ImportAvailabilityTests(TestCase):
    def setUp(self):
        self.manager = ManagerFactory()
        MemberFactory(name="田中太郎", group=self.manager.group)
        MemberFactory(name="佐藤花子", group=self.manager.group)

    @patch("hero_app.tasks.chouseisan.requests.get")
    def test_creates_job_table_and_availabilities(self, mock_get):
        mock_response = MagicMock()
        mock_response.text = SAMPLE_CSV
        mock_get.return_value = mock_response

        result = import_availability("https://example.com/csv", str(self.manager.id))

        self.assertTrue(result)
        self.assertEqual(JobTable.objects.count(), 1)
        self.assertEqual(Job.objects.count(), 2)
        # 田中: ◯, × → CAN_WORK と CANNOT_WORK
        # 佐藤: △, ◯ → NOT_CANNOT_WORK と CAN_WORK
        self.assertEqual(Availability.objects.count(), 4)

    @patch("hero_app.tasks.chouseisan.requests.get")
    def test_returns_false_on_request_error(self, mock_get):
        import requests
        mock_get.side_effect = requests.RequestException()

        result = import_availability("https://example.com/csv", str(self.manager.id))

        self.assertFalse(result)
        self.assertEqual(JobTable.objects.count(), 0)
```

- [ ] **Step 5: テストを実行**

```bash
cd backend && uv run python manage.py test hero_app.tests.tasks --settings=hero_pj.settings.test
```
Expected: OK

- [ ] **Step 6: コミット**

```bash
git add backend/hero_app/tests/tasks/
git commit -m "test: add tests for solve, assignment, and chouseisan tasks"
```

---

## Phase 5: Astro フロントエンド

### Task 12: React 統合・API クライアント・型定義

**Files:**
- Modify: `frontend/astro.config.mjs`
- Create: `frontend/src/lib/types.ts`
- Create: `frontend/src/lib/api.ts`

- [ ] **Step 1: React integration を追加**

```bash
cd frontend && bunx astro add react
# "Yes" を選択して自動設定させる
```

- [ ] **Step 2: astro.config.mjs の確認（自動更新されているはず）**

`frontend/astro.config.mjs` が以下のようになっていることを確認：

```js
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';

export default defineConfig({
  integrations: [react()],
});
```

- [ ] **Step 3: types.ts を作成**

`frontend/src/lib/types.ts` を作成：

```typescript
export interface Group {
  id: string;
  name: string;
}

export interface Department {
  id: string;
  name: string;
}

export interface Member {
  id: number;
  name: string;
  group: Group;
}

export interface Assignment {
  id: number;
  member: Member;
  assigned_at: string;
}

export type AvailabilityStatus = 0 | 1 | 2 | 10;
// 0: CANNOT_WORK, 1: CAN_WORK, 2: NOT_CANNOT_WORK, 10: UNSET

export interface Availability {
  id: number;
  member: Member;
  status: AvailabilityStatus;
}

export interface Job {
  id: number;
  name: string;
  required_member_count: number;
  start_datetime: string;
  end_datetime: string | null;
  sub_job: number | null;
  assignments: Assignment[];
  availabilities: Availability[];
}

export interface JobTable {
  id: string;
  name: string;
  start_date: string;
  end_date: string | null;
  is_active: boolean;
  group: string;
  department: string;
  jobs: Job[];
}

export interface TokenResponse {
  access: string;
  refresh: string;
}
```

- [ ] **Step 4: api.ts を作成**

`frontend/src/lib/api.ts` を作成：

```typescript
import type { JobTable, Member, TokenResponse } from './types';

const BASE_URL = import.meta.env.PUBLIC_API_URL ?? 'http://localhost:8000';

function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('access_token');
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (res.status === 401) {
    localStorage.removeItem('access_token');
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text);
  }

  return res.json() as Promise<T>;
}

export const api = {
  login: (username: string, password: string): Promise<TokenResponse> =>
    request<TokenResponse>('/api/token/', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  getJobTables: (): Promise<JobTable[]> =>
    request<JobTable[]>('/api/job-tables/'),

  getJobTable: (id: string): Promise<JobTable> =>
    request<JobTable>(`/api/job-tables/${id}/`),

  solveJobTable: (id: string): Promise<{ status: string }> =>
    request<{ status: string }>(`/api/job-tables/${id}/solve/`, {
      method: 'POST',
    }),

  resetAssignments: (id: string): Promise<{ status: string }> =>
    request<{ status: string }>(`/api/job-tables/${id}/assignments/reset/`, {
      method: 'POST',
    }),

  getMembers: (): Promise<Member[]> =>
    request<Member[]>('/api/members/'),

  importMembers: (nameList: string): Promise<Member[]> =>
    request<Member[]>('/api/members/import_members/', {
      method: 'POST',
      body: JSON.stringify({ name_list: nameList }),
    }),

  importChouseisan: (urlHash: string): Promise<{ status: string }> =>
    request<{ status: string }>('/api/chouseisan/import/', {
      method: 'POST',
      body: JSON.stringify({ url_hash: urlHash }),
    }),
};
```

- [ ] **Step 5: Astro が起動することを確認**

```bash
cd frontend && bun run build
```
Expected: エラーなし

- [ ] **Step 6: コミット**

```bash
git add frontend/astro.config.mjs frontend/src/lib/
git commit -m "feat: add React integration, TypeScript types, and API client"
```

---

### Task 13: Astro レイアウト・ページ作成

**Files:**
- Create: `frontend/src/layouts/Layout.astro`
- Create: `frontend/src/pages/index.astro`
- Create: `frontend/src/pages/login.astro`
- Create: `frontend/src/pages/job-tables/[id].astro`

- [ ] **Step 1: Layout.astro を作成**

`frontend/src/layouts/Layout.astro` を作成：

```astro
---
interface Props {
  title: string;
}
const { title } = Astro.props;
---

<!doctype html>
<html lang="ja">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{title} | 当番割り当て</title>
  </head>
  <body>
    <header>
      <nav>
        <a href="/">ホーム</a>
      </nav>
    </header>
    <main>
      <slot />
    </main>
  </body>
</html>
```

- [ ] **Step 2: index.astro を作成**

`frontend/src/pages/index.astro` を作成：

```astro
---
import Layout from '../layouts/Layout.astro';
import JobTableList from '../components/JobTableList';
---

<Layout title="仕事テーブル一覧">
  <h1>仕事テーブル一覧</h1>
  <JobTableList client:load />
</Layout>
```

- [ ] **Step 3: login.astro を作成**

`frontend/src/pages/login.astro` を作成：

```astro
---
import Layout from '../layouts/Layout.astro';
import LoginForm from '../components/LoginForm';
---

<Layout title="ログイン">
  <h1>ログイン</h1>
  <LoginForm client:load />
</Layout>
```

- [ ] **Step 4: job-tables/[id].astro を作成**

```bash
mkdir -p frontend/src/pages/job-tables
```

`frontend/src/pages/job-tables/[id].astro` を作成：

```astro
---
import Layout from '../../layouts/Layout.astro';
import JobTableDetail from '../../components/JobTableDetail';

const { id } = Astro.params;
---

<Layout title="仕事テーブル詳細">
  <JobTableDetail client:load id={id!} />
</Layout>
```

- [ ] **Step 5: ビルド確認**

```bash
cd frontend && bun run build
```
Expected: エラーなし

- [ ] **Step 6: コミット**

```bash
git add frontend/src/layouts/ frontend/src/pages/
git commit -m "feat: add Astro layout and pages (index, login, job-table detail)"
```

---

### Task 14: React コンポーネント実装

**Files:**
- Create: `frontend/src/components/LoginForm.tsx`
- Create: `frontend/src/components/JobTableList.tsx`
- Create: `frontend/src/components/JobTableDetail.tsx`

- [ ] **Step 1: LoginForm.tsx を作成**

`frontend/src/components/LoginForm.tsx` を作成：

```tsx
import { useState } from 'react';
import { api } from '../lib/api';

export default function LoginForm() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { access } = await api.login(username, password);
      localStorage.setItem('access_token', access);
      window.location.href = '/';
    } catch {
      setError('ユーザー名またはパスワードが正しくありません');
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <div>
        <label htmlFor="username">ユーザー名</label>
        <input
          id="username"
          type="text"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />
      </div>
      <div>
        <label htmlFor="password">パスワード</label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
      </div>
      {error && <p style={{ color: 'red' }}>{error}</p>}
      <button type="submit" disabled={loading}>
        {loading ? 'ログイン中...' : 'ログイン'}
      </button>
    </form>
  );
}
```

- [ ] **Step 2: JobTableList.tsx を作成**

`frontend/src/components/JobTableList.tsx` を作成：

```tsx
import { useState, useEffect } from 'react';
import { api } from '../lib/api';
import type { JobTable } from '../lib/types';

export default function JobTableList() {
  const [jobTables, setJobTables] = useState<JobTable[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getJobTables()
      .then(setJobTables)
      .catch(() => setError('データの取得に失敗しました'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>読み込み中...</p>;
  if (error) return <p style={{ color: 'red' }}>{error}</p>;
  if (jobTables.length === 0) return <p>仕事テーブルがありません</p>;

  return (
    <ul>
      {jobTables.map((jt) => (
        <li key={jt.id}>
          <a href={`/job-tables/${jt.id}`}>{jt.name}</a>
          <span> ({jt.start_date} 〜 {jt.end_date ?? '未設定'})</span>
        </li>
      ))}
    </ul>
  );
}
```

- [ ] **Step 3: JobTableDetail.tsx を作成**

`frontend/src/components/JobTableDetail.tsx` を作成：

```tsx
import { useState, useEffect } from 'react';
import { api } from '../lib/api';
import type { JobTable, Job } from '../lib/types';

interface Props {
  id: string;
}

export default function JobTableDetail({ id }: Props) {
  const [jobTable, setJobTable] = useState<JobTable | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function loadJobTable() {
    setLoading(true);
    try {
      const data = await api.getJobTable(id);
      setJobTable(data);
    } catch {
      setError('データの取得に失敗しました');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadJobTable(); }, [id]);

  async function handleSolve() {
    setActionLoading(true);
    setMessage(null);
    try {
      await api.solveJobTable(id);
      setMessage('割り当てが完了しました');
      await loadJobTable();
    } catch {
      setMessage('割り当てに失敗しました');
    } finally {
      setActionLoading(false);
    }
  }

  async function handleReset() {
    setActionLoading(true);
    setMessage(null);
    try {
      await api.resetAssignments(id);
      setMessage('割り当てをリセットしました');
      await loadJobTable();
    } catch {
      setMessage('リセットに失敗しました');
    } finally {
      setActionLoading(false);
    }
  }

  if (loading) return <p>読み込み中...</p>;
  if (error || !jobTable) return <p style={{ color: 'red' }}>{error ?? 'エラー'}</p>;

  return (
    <div>
      <h2>{jobTable.name}</h2>
      <p>{jobTable.start_date} 〜 {jobTable.end_date ?? '未設定'}</p>

      <div>
        <button onClick={handleSolve} disabled={actionLoading}>割り当て実行</button>
        <button onClick={handleReset} disabled={actionLoading}>リセット</button>
      </div>
      {message && <p>{message}</p>}

      <table>
        <thead>
          <tr>
            <th>仕事名</th>
            <th>開始日時</th>
            <th>必要人数</th>
            <th>割り当て</th>
          </tr>
        </thead>
        <tbody>
          {jobTable.jobs.map((job: Job) => (
            <tr key={job.id}>
              <td>{job.name}</td>
              <td>{new Date(job.start_datetime).toLocaleString('ja-JP')}</td>
              <td>{job.required_member_count}</td>
              <td>
                {job.assignments.map((a) => a.member.name).join(', ') || '未割り当て'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

- [ ] **Step 4: ビルド確認**

```bash
cd frontend && bun run build
```
Expected: エラーなし

- [ ] **Step 5: コミット**

```bash
git add frontend/src/components/
git commit -m "feat: add LoginForm, JobTableList, JobTableDetail React components"
```

---

## 完了確認

- [ ] **バックエンド全テストを実行**

```bash
cd backend && uv run python manage.py test hero_app.tests --settings=hero_pj.settings.test
```
Expected: OK（全テストパス）

- [ ] **フロントエンドビルドを確認**

```bash
cd frontend && bun run build
```
Expected: エラーなし

- [ ] **開発サーバーで動作確認（任意）**

```bash
# バックエンド
cd backend && uv run python manage.py migrate --settings=hero_pj.settings.dev
cd backend && uv run python manage.py runserver --settings=hero_pj.settings.dev

# フロントエンド（別ターミナル）
cd frontend && bun run dev
```
