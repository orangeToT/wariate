from .graph import Graph, Cost
from heapq import heappop, heappush
import logging

logger = logging.getLogger(__name__)


def dijkstra(graph: Graph):
    logger.info("Start dijkstra")
    init_distance(graph)
    init_used(graph)

    start = graph.nodes[0]
    start.dist = Cost.empty()
    queue = [start]
    while queue:
        tmp = heappop(queue)
        if tmp.used:
            continue
        tmp.used = True
        for next in tmp.nexts:
            if next.cap <= 0:
                continue
            if next.node_to.used:
                continue
            cost = tmp.dist + next.cost + tmp.pot - next.node_to.pot
            if cost < next.node_to.dist:
                next.node_to.dist = cost
                next.node_to.prev = next
                heappush(queue, next.node_to)
    logger.info("End dijkstra")


def init_distance(graph: Graph) -> None:
    for node in graph.nodes:
        node.dist = Cost.inf()


def init_used(graph) -> None:
    for node in graph.nodes:
        node.used = False
