from django.urls import path, include
from django.contrib.auth import views as auth_views
from . import views


app_name = "hero_app"

manager_urlpatterns = [
    # path(
    #     "job-table/create/",
    #     views.create_job_view,
    #     name="manager_job_table_create",
    # ),
    path(
        "job-table/",
        views.ManagerJobTableListView.as_view(),
        name="manager_job_table_list",
    ),
    path(
        "job-table/<uuid:pk>/",
        views.ManagerJobTableDetailView.as_view(),
        name="manager_job_table_detail",
    ),
    path(
        "import/",
        views.ChouseisanImportView.as_view(),
        name="chouseisan_import",
    ),
    path(
        "member/import/",
        views.MemberImportView.as_view(),
        name="member_import",
    ),
]

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("manager/", include(manager_urlpatterns)),
]
