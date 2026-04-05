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
            return JobTable.objects.prefetch_related(
                "job__assignment__member", "job__availability__member"
            ).order_by("-start_date")
        return JobTable.objects.filter(
            group=user.group, department=user.department
        ).prefetch_related(
            "job__assignment__member", "job__availability__member"
        ).order_by("-start_date")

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
        return Response({"status": "failed"}, status=status.HTTP_502_BAD_GATEWAY)
