"""Regression coverage for natural lesson titles and curriculum scope gating."""

import unittest

from backend.agents.knowledge_agent import KnowledgeAgent


class KnowledgeScopeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = KnowledgeAgent()

    def request(self, topic):
        return {"subject": "science", "grade": 1, "topic": topic, "duration_minutes": 35,
                "language": "ar", "class_profile": "heterogeneous", "resources": ["board", "paper"]}

    def test_body_and_my_food_matches_sourced_nutrition(self):
        result = self.agent.run({"request": self.request("جسمي وغذائي")})
        self.assertEqual(result.status, "success", result.limitations)
        self.assertTrue(result.official_objectives)
        self.assertTrue(result.pedagogical_references)
        self.assertTrue(all("grade_1/science/" in item.source_path for item in result.official_objectives))
        self.assertFalse(any(item.metadata.get("chunk_type") == "example" for item in result.pedagogical_references))

    def test_unrelated_topic_is_not_confirmed_by_semantic_neighbors(self):
        result = self.agent.run({"request": self.request("الاندماج النووي")})
        self.assertIn(result.status, {"needs_clarification", "insufficient_evidence"})
