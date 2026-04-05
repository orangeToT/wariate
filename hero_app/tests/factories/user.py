import factory
from factory.django import DjangoModelFactory
from hero_app.models.user import Group, Department, Manager


class GroupFactory(DjangoModelFactory):
    class Meta:
        model = Group

    name = factory.Sequence(lambda n: f"group{n}")


class DepartmentFactory(DjangoModelFactory):
    class Meta:
        model = Department

    name = factory.Sequence(lambda n: f"department{n}")


class ManagerFactory(DjangoModelFactory):
    class Meta:
        model = Manager

    username = factory.Sequence(lambda n: f"manager{n}")
    email = factory.LazyAttribute(lambda obj: f"{obj.username}@example.com")

    group = factory.SubFactory(GroupFactory)
    department = factory.SubFactory(DepartmentFactory)
