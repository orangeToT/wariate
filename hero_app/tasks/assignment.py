from .graph import Graph, StartNode, DayNode, SubJobNode, JobNode
from ..models import Assignment, JobTable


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
                            Assignment(job_id=job.job_id, member=member_id)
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
    Assignment.objects.bulk_create(assignments)


def delete_all_assignment(table_id: str):
    job_table = JobTable.objects.get(id=table_id)
    for job in job_table.job.all():
        job.assignment.all().delete()
