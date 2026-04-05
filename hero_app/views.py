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


from .models import JobTable, SubJob, Member, Job
from .forms import MemberImportForm, JobTableForm, JobFormSet
from .tasks.chouseisan import normalize_member
from .tasks.solve import solve
from .tasks.assignment import delete_all_assignment


class HomeView(TemplateView):
    template_name = "hero_app/home.html"


@transaction.atomic
def create_job_view(request):
    if request.method == "POST":
        parent_form = JobTableForm(request.POST)
        formset = JobFormSet(request.POST, prefix="jobs")

        if parent_form.is_valid() and formset.is_valid():
            job_table = parent_form.save()

            jobs = formset.save(commit=False)

            for deleted_obj in formset.deleted_objects:
                deleted_obj.delete()

            sub_jobs = {}

            for form in formset.forms:
                if (
                    form.is_valid()
                    and form.instance in jobs
                    and not form.cleaned_data.get("DELETE")
                ):
                    job_instance = form.instance

                    job_instance.job_table = job_table

                    sj_id = form.cleaned_data.get("temp_group_id")
                    if sj_id:
                        if sj_id not in sub_jobs:
                            sub_jobs[sj_id] = SubJob.objects.create()
                        job_instance.sub_job = sub_jobs[sj_id]

                    job_instance.save()

            return redirect("完了ページのURL名")

    else:
        parent_form = JobTableForm()
        formset = JobFormSet(prefix="jobs")

    return render(
        request,
        "hero_app/manager_job_table_create.html",
        {
            "parent_form": parent_form,
            "formset": formset,
        },
    )


# def manager_job_table_create_view(request):
#     if request.method == "POST":
#         # jon_table = JobTable.objects.create(
#         #         title = request.POST['title'],
#         #         text = request.POST['text']
#         #         )
#         # job =
#         data = json.loads(request.body)
#         job_table = {
#             "name": data.get("name"),
#             "start_date": date.fromisoformat(data.get("start_date")),
#             "end_date": date.fromisoformat(data.get("end_date")),
#             "group": request.user.group,
#             "department": request.user.department,
#         }
#         job_table_obj = JobTable.objects.create(job_table)
#         jobs = [
#             {
#                 "job_table": job_table_obj,
#                 "name": job.get("name"),
#                 "required_member_count": job.get("required_member_count"),
#                 "start_datetime": timezone.datetime.fromisoformat(
#                     job.get("start_datetime")
#                 ),
#                 "end_datetime": timezone.datetime.fromisoformat(
#                     job.get("end_datetime")
#                 ),
#             }
#             for job in data["jobs"]
#         ]
#         return redirect("hero_app:home")
#     elif request.method == "GET":
#         return render(request, "hero_app/manager_job_table_create.html")


class ManagerJobTableListView(LoginRequiredMixin, ListView):
    template_name = "hero_app/manager_job_table_list.html"
    ordering = "-start_date"

    def get_queryset(self):
        if self.user.is_superuser:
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
        # self.get_object().refresh_from_db()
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
