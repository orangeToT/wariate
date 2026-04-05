import uuid

from django.db import models
from django.contrib.auth.models import AbstractUser


class Manager(AbstractUser):
    id = models.UUIDField(
        primary_key=True, db_index=True, default=uuid.uuid4, editable=False
    )
    group = models.ForeignKey(
        "Group",
        verbose_name="所属ブロック",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    department = models.ForeignKey(
        "Department",
        verbose_name="所属部局",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    first_name = None
    last_name = None

    class Meta:
        verbose_name = "Manager"


class Department(models.Model):
    id = models.UUIDField(
        primary_key=True, db_index=True, default=uuid.uuid4, editable=False
    )
    name = models.CharField(max_length=32)

    def __str__(self):
        return self.name


class Group(models.Model):
    id = models.UUIDField(
        primary_key=True, db_index=True, default=uuid.uuid4, editable=False
    )
    name = models.CharField(max_length=32)

    def __str__(self):
        return self.name
