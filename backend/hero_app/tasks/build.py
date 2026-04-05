import logging

from .graph import (
    Graph,
    Edge,
    Cost,
    StartNode,
    EndNode,
    MemberNode,
    DayNode,
    SubJobNode,
    JobNode,
)
from ..models import Job, Availability

from .utils import get_member_count


logger = logging.getLogger(__name__)


def get_edge_pair(node_from, node_to, cap, cost):
    edge = Edge(node_from=node_from, node_to=node_to, cost=cost, cap=cap)
    rev_edge = Edge(node_from=node_to, node_to=node_from, cost=-cost, cap=0)
    edge.rev = rev_edge
    rev_edge.rev = edge
    return edge, rev_edge


class GraphManager:
    def __init__(self, table_id):
        self.table_id = table_id
        self.graph = Graph()

    def build_graph(self):
        logger.info("Start build_graph()")
        graph = self.graph
        logger.info("Reset graph")
        graph.reset()

        # Start and End Nodes
        logger.info("--StartNode and EndNode")
        start = StartNode()
        end = EndNode()
        graph.append(start)
        graph.append(end)
        logger.info("||StartNode and EndNode")

        # Job Nodes
        logger.info("--JobNode")
        jobs = Job.objects.filter(job_table__id=self.table_id)
        for job in jobs:
            job_node = JobNode(job_id=job.id, require=job.required_member_count)
            end.job_nodes[job.id] = job_node
            graph.append(job_node)

            # Member Nodes
            for availability in job.availability.filter(
                status__in=[
                    Availability.Status.CAN_WORK,
                    Availability.Status.NOT_CANNOT_WORK,
                ]
            ):
                member = availability.member
                if member.id not in start.member_nodes:
                    member_node = MemberNode(
                        member_id=member.id, count=get_member_count(member.id)
                    )
                    start.member_nodes[member.id] = member_node
                    graph.append(member_node)
                else:
                    member_node = next(
                        mn
                        for m_id, mn in start.member_nodes.items()
                        if m_id == member.id
                    )
                # Day Nodes
                if job.date not in member_node.day_nodes:
                    day_node = DayNode(date=job.date)
                    member_node.day_nodes[job.date] = day_node
                    graph.append(day_node)
                else:
                    day_node = member_node.day_nodes[job.date]
                # SubJob Nodes or Job Nodes
                if job.sub_job:
                    if sub_job_node := next(
                        (
                            sjn
                            for sjn in day_node.sub_job_nodes.values()
                            if job.id in sjn.job_ids
                        ),
                        None,
                    ):
                        pass
                    else:
                        sub_job_node = SubJobNode(
                            job_ids=job.sub_job.job.values_list("id", flat=True)
                        )
                        day_node.sub_job_nodes[job.sub_job.id] = sub_job_node
                        graph.append(sub_job_node)
                    if availability.status == Availability.Status.CAN_WORK:
                        sub_job_node.job_nodes[job.id] = job_node
                    elif availability.status == Availability.Status.NOT_CANNOT_WORK:
                        sub_job_node.not_cannot_job_nodes[job.id] = job_node
                else:
                    if availability.status == Availability.Status.CAN_WORK:
                        day_node.job_nodes[job.id] = job_node
                    elif availability.status == Availability.Status.NOT_CANNOT_WORK:
                        day_node.not_cannot_job_nodes[job.id] = job_node

        # Edges Start to Member
        for member_node in start.member_nodes.values():
            for i in range(
                sum(
                    len(dn.job_nodes) + len(dn.sub_job_nodes)
                    for dn in member_node.day_nodes.values()
                )
            ):
                front, rev = get_edge_pair(
                    start, member_node, cap=1, cost=Cost(i + member_node.count, i, 0, 0)
                )
                start.nexts.append(front)
                member_node.nexts.append(rev)
            # Edges Member to Day
            for day_node in member_node.day_nodes.values():
                for i in range(len(day_node.job_nodes) + len(day_node.sub_job_nodes)):
                    front, rev = get_edge_pair(
                        member_node, day_node, cap=1, cost=Cost(0, 0, i, 0)
                    )
                    member_node.nexts.append(front)
                    day_node.nexts.append(rev)
                # Edges Day to Job
                for job_node in day_node.job_nodes.values():
                    front, rev = get_edge_pair(
                        day_node, job_node, cap=1, cost=Cost(0, 0, 0, 0)
                    )
                    day_node.nexts.append(front)
                    job_node.nexts.append(rev)

                for job_node in day_node.not_cannot_job_nodes.values():
                    front, rev = get_edge_pair(
                        day_node, job_node, cap=1, cost=Cost(0, 0, 0, 1)
                    )
                    day_node.nexts.append(front)
                    job_node.nexts.append(rev)
                # Edges Day to SubJob
                for sub_job_node in day_node.sub_job_nodes.values():
                    front, rev = get_edge_pair(
                        day_node, sub_job_node, cap=1, cost=Cost(0, 0, 0, 0)
                    )
                    day_node.nexts.append(front)
                    sub_job_node.nexts.append(rev)
                    # Edges SubJob to Job
                    for job_node in sub_job_node.job_nodes.values():
                        front, rev = get_edge_pair(
                            sub_job_node, job_node, cap=1, cost=Cost(0, 0, 0, 0)
                        )
                        sub_job_node.nexts.append(front)
                        job_node.nexts.append(rev)
                    for job_node in sub_job_node.not_cannot_job_nodes.values():
                        front, rev = get_edge_pair(
                            sub_job_node, job_node, cap=1, cost=Cost(0, 0, 0, 1)
                        )
                        sub_job_node.nexts.append(front)
                        job_node.nexts.append(rev)
        # Edges Job to End
        for job_node in end.job_nodes.values():
            front, rev = get_edge_pair(
                job_node, end, cap=job_node.require, cost=Cost(0, 0, 0, 0)
            )
            job_node.nexts.append(front)
            end.nexts.append(rev)
