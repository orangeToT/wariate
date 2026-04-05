from .mincostflow import mincostflow
from .build import GraphManager
from .graph import Graph, StartNode, DayNode, SubJobNode, JobNode, EndNode
from ..models import Assignment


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


def get_assignment(graph: Graph):
    assignments: list[Assignment] = []
    start: StartNode = graph.nodes[0]
    for member_id, member in start.member_nodes.items():
        for edge_MtoD in member.nexts:
            if (
                isinstance(edge_MtoD.node_to, DayNode) and edge_MtoD.cap == 0
            ):  # TODO: GOでのここがなんで存在するのかわからない&& edgeMtoD.Cost.(*cost).Day == 0
                day = edge_MtoD.node_to
                for edge_DtoJSJ in day.nexts:
                    if (
                        isinstance(edge_DtoJSJ.node_to, JobNode)
                        and edge_DtoJSJ.cap == 0
                    ):
                        job = edge_DtoJSJ.node_to
                        assignments.append(
                            Assignment(job_id=job.job_id, member_id=member_id)
                        )
                    elif (
                        isinstance(edge_DtoJSJ.node_to, SubJobNode)
                        and edge_DtoJSJ.cap == 0
                    ):
                        sub_job = edge_DtoJSJ.node_to
                        for edge_SJtoJ in sub_job.nexts:
                            if (
                                isinstance(edge_SJtoJ.node_to, JobNode)
                                and edge_SJtoJ.cap == 0
                            ):
                                job = edge_SJtoJ.node_to
                                assignments.append(
                                    Assignment(job_id=job.job_id, member=member_id)
                                )
    print(assignments)
    Assignment.objects.bulk_create(assignments)
