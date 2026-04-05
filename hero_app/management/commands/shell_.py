from django.core.management.commands import shell


from hero_app.tasks.graph import (
    Node,
    MemberNode,
    EndNode,
    StartNode,
    DayNode,
    JobNode,
    SubJobNode,
    Edge,
    Graph,
)

from hero_app.tasks.build import GraphManager, get_edge_pair
from hero_app.tasks.solve import solve, get_assignment, get_required_flow
from hero_app.tasks.dijkstra import dijkstra
from hero_app.tasks.mincostflow import (
    mincostflow,
    init_potential,
    update_capacity,
    update_potential,
)
from hero_app.tests.factories.assignment import (
    MemberFactory,
    JobFactory,
    JobTableFactory,
    AvailabilityFactory,
)
from hero_app.tests.factories.user import (
    ManagerFactory,
    GroupFactory,
    DepartmentFactory,
)


graph = [
    Node,
    MemberNode,
    EndNode,
    StartNode,
    DayNode,
    JobNode,
    SubJobNode,
    Edge,
    Graph,
]


factory_assignment = [MemberFactory, JobFactory, JobTableFactory, AvailabilityFactory]
factory_user = [ManagerFactory, GroupFactory, DepartmentFactory]
build = [GraphManager, get_edge_pair]
_solve = [solve, get_required_flow, get_assignment]
_mincostflow = [mincostflow, init_potential, update_capacity, update_potential]
_dijkstra = [dijkstra]


class Command(shell.Command):
    def get_auto_imports(self):
        return (
            super().get_auto_imports()
            + ["datetime.date"]
            + ["uuid.UUID"]
            + ["hero_app.tasks.mincostflow." + i.__name__ for i in _mincostflow]
            + ["hero_app.tasks.dijkstra." + i.__name__ for i in _dijkstra]
            + ["hero_app.tasks.graph." + i.__name__ for i in graph]
            + ["hero_app.tasks.build." + i.__name__ for i in build]
            + ["hero_app.tasks.solve." + i.__name__ for i in _solve]
            + [
                "hero_app.tests.factories.assignment." + i.__name__
                for i in factory_assignment
            ]
            + ["hero_app.tests.factories.user." + i.__name__ for i in factory_user]
        )
