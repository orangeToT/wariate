from .graph import Graph, Cost, Node
from .dijkstra import dijkstra
import logging

logger = logging.getLogger(__name__)


def mincostflow(graph: Graph, flows: int):
    init_potential(graph)
    goal = graph.nodes[1]

    while flows > 0:
        dijkstra(graph)
        if not goal.used:
            return flows, goal.pot
        update_potential(graph)
        update_capacity(goal)
        flows -= 1

    return flows, goal.pot


def init_potential(graph: Graph):
    for node in graph.nodes:
        node.pot = Cost.empty()


def update_capacity(goal: Node):
    tmp = goal
    while tmp.prev:
        tmp.prev.cap -= 1
        tmp.prev.rev.cap += 1
        tmp = tmp.prev.node_from


def update_potential(graph: Graph):
    for node in graph.nodes:
        if node.used:
            node.pot = node.pot + node.dist
