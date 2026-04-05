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
    path(
        "chouseisan/import/",
        views.ChouseisanImportView.as_view(),
        name="chouseisan_import",
    ),
    path("", include(router.urls)),
]
