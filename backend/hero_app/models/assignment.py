import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.functional import cached_property

from .user import Manager, Group, Department


class Member(models.Model):
    name = models.CharField(max_length=32)
    group = models.ForeignKey("Group", on_delete=models.PROTECT)

    def __str__(self):
        return self.name


class JobTable(models.Model):
    id = models.UUIDField(
        primary_key=True, db_index=True, default=uuid.uuid4, editable=False
    )
    name = models.CharField(
        _("テーブル名"),
        max_length=128,
    )
    created_by = models.ForeignKey(
        Manager,
        on_delete=models.SET_NULL,
        verbose_name=_("作成者"),
        blank=True,
        null=True,
    )
    start_date = models.DateField(_("開始日"))
    end_date = models.DateField(_("終了日"), blank=True, null=True)
    is_active = models.BooleanField(
        _("入力受付中"),
        default=True,
        help_text=_("この期間の当番入力（希望）を受け付けているか"),
    )
    group = models.ForeignKey(
        Group,
        on_delete=models.DO_NOTHING,
        verbose_name=_("割り当てるグループ"),
        blank=True,
        null=True,
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.DO_NOTHING,
        verbose_name=_("管理部局"),
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = _("仕事テーブル")
        verbose_name_plural = _("仕事テーブル")

    def __str__(self):
        return self.name


class Job(models.Model):
    job_table = models.ForeignKey(
        JobTable,
        on_delete=models.CASCADE,
        related_name="job",
        verbose_name=_("仕事テーブル"),
    )
    name = models.CharField(
        _("仕事名"), max_length=128, help_text=_("昼炊事当"), blank=True
    )
    required_member_count = models.PositiveIntegerField(_("必要人数"), default=1)
    start_datetime = models.DateTimeField(_("開始日時"))
    end_datetime = models.DateTimeField(_("終了日時"), blank=True, null=True)
    sub_job = models.ForeignKey(
        "SubJob", on_delete=models.SET_NULL, null=True, blank=True, related_name="job"
    )

    @cached_property
    def date(self):
        return self.start_datetime.date()

    class Meta:
        verbose_name = _("仕事")
        verbose_name_plural = _("仕事")
        ordering = ["start_datetime"]

    def __str__(self):
        return f"{self.name}"


# TODO: Jobが一つも紐づいてないSubJobの削除処理をどうするか
class SubJob(models.Model):
    class Meta:
        verbose_name = _("同一時間帯の仕事")
        verbose_name_plural = _("同一時間帯の仕事")

    def __str__(self):
        return f"{self.id})"


class Availability(models.Model):
    class Status(models.IntegerChoices):
        CANNOT_WORK = 0, _("不可")
        CAN_WORK = 1, _("可能")
        NOT_CANNOT_WORK = 2, _("どちらでもない")
        UNSET = 10, _("未入力")

    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        related_name="availability",
        verbose_name=_("ユーザー"),
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="availability",
        verbose_name=_("仕事"),
    )
    status = models.IntegerField(
        _("入力状態"), choices=Status.choices, default=Status.UNSET
    )

    class Meta:
        verbose_name = _("入力")
        verbose_name_plural = _("入力")
        # 1人のユーザーは、1つの仕事に対して1つの入力しか持てない
        constraints = [
            models.UniqueConstraint(
                fields=["member", "job"], name="unique_member_job_availability"
            )
        ]

    def __str__(self):
        return f"{self.member.name} - {self.job.name}: {self.get_status_display()}"


class Assignment(models.Model):
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="assignment",
        verbose_name=_("仕事"),
    )
    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        related_name="assignment",
        verbose_name=_("割り当てられたユーザー"),
    )
    assigned_at = models.DateTimeField(_("割当日時"), auto_now_add=True)

    class Meta:
        verbose_name = _("割当")
        verbose_name_plural = _("割当")
        # 1つの仕事に同じユーザーが2重に割り当てられるのを防ぐ
        constraints = [
            models.UniqueConstraint(
                fields=["job", "member"], name="unique_job_member_assignment"
            )
        ]

    def __str__(self):
        return f"{self.job.name}: {self.member.name}"


class ExtraAssignmentCount(models.Model):
    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        related_name="extra_assignment_count",
        verbose_name=_("ユーザー"),
    )
    extra_count = models.IntegerField(_("追加累計割当総数"), default=0)

    class Meta:
        verbose_name = _("追加累計割当総数")
        verbose_name_plural = _("追加累計割当総数")

    def __str__(self):
        return f"{self.member.name}: {self.extra_count}"
