from __future__ import annotations  # 自己参照型定義のため
from dataclasses import dataclass, field
from .utils import get_priority
from datetime import date


@dataclass
class Cost:
    total: int
    tmp: int
    day: int
    lvl: int

    max_cost = 2**31

    @classmethod
    def empty(cls):
        return cls(0, 0, 0, 0)

    @classmethod
    def inf(cls):
        return cls(*([cls.max_cost] * 4))

    def __add__(self, cost):
        return Cost(
            self.total + cost.total,
            self.tmp + cost.tmp,
            self.day + cost.day,
            self.lvl + cost.lvl,
        )

    def __sub__(self, cost):
        return Cost(
            self.total - cost.total,
            self.tmp - cost.tmp,
            self.day - cost.day,
            self.lvl - cost.lvl,
        )

    def __neg__(self):
        return Cost(-self.total, -self.tmp, -self.day, -self.lvl)

    def __lt__(self, cost):
        priorities = get_priority()
        for priority in priorities:
            if getattr(self, priority) != getattr(cost, priority):
                return getattr(self, priority) < getattr(cost, priority)
        return True  # when all the costs are same


@dataclass
class Node:
    dist: Cost = field(default_factory=Cost.inf)
    pot: Cost = None
    nexts: list[Edge] = field(default_factory=list)
    used = False
    prev: Edge = None

    def append(self, edge: Edge):
        self.nexts.append(edge)

    # For heap queueing
    def __lt__(self, node: Node):
        return self.dist < node.dist


# TODO: 各ノードに、エッジを貼るための次のノードを保持させているが、dict[str, Node]でなく、list[Node]にしても良いかもしれない
@dataclass
class StartNode(Node):
    member_nodes: dict[int, MemberNode] = field(default_factory=dict)


@dataclass
class EndNode(Node):
    job_nodes: dict[int, JobNode] = field(default_factory=dict)


@dataclass
class MemberNode(Node):
    member_id: int = None
    count: int = None
    day_nodes: dict[date, DayNode] = field(default_factory=dict)


@dataclass
class DayNode(Node):
    date: date = None
    sub_job_nodes: dict[int, SubJobNode] = field(default_factory=dict)
    job_nodes: dict[int, JobNode] = field(default_factory=dict)
    not_cannot_job_nodes: dict[int, JobNode] = field(default_factory=dict)


@dataclass
class SubJobNode(Node):
    # sub_job_id: int
    job_ids: list[int] = field(default_factory=list)
    job_nodes: dict[int, JobNode] = field(default_factory=dict)
    not_cannot_job_nodes: dict[int, JobNode] = field(default_factory=dict)


@dataclass
class JobNode(Node):
    job_id: int = None
    require: int = None


@dataclass
class Edge:
    node_from: Node
    node_to: Node
    cost: Cost
    cap: int
    rev: Edge = None


@dataclass
class Graph:
    nodes: list[Node] = field(default_factory=list)

    def append(self, node: Node):
        self.nodes.append(node)

    def reset(self):
        self.nodes = []
