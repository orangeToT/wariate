import logging
from .mincostflow import mincostflow
from .build import GraphManager
from .graph import EndNode
from .assignment import get_assignment

logger = logging.getLogger(__name__)


def solve(table_id: str):
    gm = GraphManager(table_id=table_id)
    gm.build_graph()
    graph = gm.graph
    flow, _ = mincostflow(graph, get_required_flow(graph.nodes[1]))
    if flow == 0:
        get_assignment(graph)
        return True
    else:
        return False


def get_required_flow(end: EndNode):
    return sum(map(lambda x: x.require, end.job_nodes.values()))
