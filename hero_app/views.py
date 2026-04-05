from django.shortcuts import redirect
from django.views.generic import (
    ListView,
    DetailView,
    TemplateView,
    FormView,
)
from django.contrib.auth.mixins import LoginRequiredMixin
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
