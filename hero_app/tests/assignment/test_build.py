from django.test import TestCase
from hero_app.tasks.graph import (
    Cost,
    Node,
    StartNode,
    EndNode,
    MemberNode,
    DayNode,
    SubJobNode,
    JobNode,
)
from hero_app.tasks.build import get_edge_pair, GraphManager
from hero_app.models.assignment import Availability
from ..factories import JobFactory, MemberFactory, JobTableFactory, AvailabilityFactory


class BuildTests(TestCase):
    def setUp(self):
        self.job_table = JobTableFactory()
        self.members = MemberFactory.create_batch(5)
        self.jobs = JobFactory.create_batch(
            3, job_table=self.job_table, required_member_count=1
        )
        for member in self.members:
            for job in self.jobs:
                AvailabilityFactory(
                    member=member, job=job, status=Availability.Status.CAN_WORK
                )

    def test_get_edge_pair(self):
        node_from = Node()
        node_to = Node()
        cap = 5
        cost = Cost(10, 20, 30, 40)
        edge, rev_edge = get_edge_pair(node_from, node_to, cap, cost)

        self.assertEqual(edge.node_from, node_from)
        self.assertEqual(edge.node_to, node_to)
        self.assertEqual(edge.cap, cap)
        self.assertEqual(edge.cost, cost)

        self.assertEqual(rev_edge.node_from, node_to)
        self.assertEqual(rev_edge.node_to, node_from)
        self.assertEqual(rev_edge.cap, 0)
        self.assertEqual(rev_edge.cost, -cost)

        self.assertEqual(edge.rev, rev_edge)
        self.assertEqual(rev_edge.rev, edge)

    def test_build_graph(self):
        job_table = self.job_table

        gm = GraphManager(table_id=job_table.id)
        gm.build_graph()
        graph = gm.graph

        # Check StartNode and EndNode
        start = graph.nodes[0]
        end = graph.nodes[1]
        self.assertIsInstance(start, StartNode)
        self.assertIsInstance(end, EndNode)

        for start_node_edge in start.nexts:
            member_node = start_node_edge.node_to
            self.assertIsInstance(member_node, MemberNode)
            self.assertIn(member_node.member_id, [m.id for m in self.members])
            for member_node_edge in member_node.nexts:
                day_or_start_node = member_node_edge.node_to
                self.assertIsInstance(day_or_start_node, (StartNode, DayNode))
                if isinstance(day_or_start_node, DayNode):
                    for day_node_edge in day_or_start_node.nexts:
                        sub_job_or_job_node = day_node_edge.node_to
                        self.assertIsInstance(
                            sub_job_or_job_node, (MemberNode, SubJobNode, JobNode)
                        )
                        if isinstance(sub_job_or_job_node, SubJobNode):
                            for sub_job_node_edge in sub_job_or_job_node.nexts:
                                job_node = sub_job_node_edge.node_to
                                self.assertIsInstance(job_node, (DayNode, JobNode))
                                if isinstance(job_node, JobNode):
                                    self.assertIn(job_node.job_id, [j.id for j in self.jobs])  # fmt: skip
                                    self.assertIn(end, [edge.node_to for edge in job_node.nexts])  # fmt: skip
                                    for job_node_edge in job_node.nexts:
                                        end_node = job_node_edge.node_to
                                        self.assertIsInstance(
                                            end_node, (EndNode, SubJobNode)
                                        )
                                        if isinstance(end_node, EndNode):
                                            self.assertEqual(end_node, end)
                        elif isinstance(sub_job_or_job_node, JobNode):
                            job_node = sub_job_or_job_node
                            self.assertIn(job_node.job_id, [j.id for j in self.jobs])  # fmt: skip
                            self.assertIn(end, [edge.node_to for edge in job_node.nexts])  # fmt: skip
                            for job_node_edge in job_node.nexts:
                                end_node = job_node_edge.node_to
                                self.assertIsInstance(end_node, (EndNode, DayNode))
                                if isinstance(end_node, EndNode):
                                    self.assertEqual(end_node, end)

        for end_node_edge in end.nexts:
            job_node = end_node_edge.node_to
            self.assertIsInstance(job_node, JobNode)
            self.assertIn(job_node.job_id, (j.id for j in self.jobs))
            job = next(j for j in self.jobs if j.id == job_node.job_id)
            self.assertIsNotNone(job)
            self.assertEqual(job_node.require, job.required_member_count)

    def test_node_used_is_instance_attribute(self):
        """Node.used がインスタンス間で共有されないことを確認"""
        from hero_app.tasks.graph import Node

        node1 = Node()
        node2 = Node()
        node1.used = True
        self.assertFalse(node2.used)
