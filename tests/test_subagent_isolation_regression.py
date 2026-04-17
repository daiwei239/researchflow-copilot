import unittest
from unittest.mock import patch

from app.agents.sub_agents.summary_agent import run_summary_agent


class SubagentIsolationRegressionTests(unittest.TestCase):
    def test_summary_subagent_uses_minimal_input_and_contract_messages(self):
        captured: dict = {}

        def _fake_summary_run(self, **kwargs):
            captured.update(kwargs)
            return {
                "success": True,
                "result": "isolated summary",
                "meta": {
                    "messages": [
                        {
                            "role": "system",
                            "content": "SummarySkill: executed with isolated input.",
                        }
                    ]
                },
                "error": None,
            }

        with patch(
            "app.agents.sub_agents.summary_agent.SummarySkill.run",
            _fake_summary_run,
        ):
            result = run_summary_agent(
                {
                    "user_query": "follow-up question",
                    "retrieved_context": "ctx",
                    "planning_result": "plan",
                    "document_path": "paper.pdf",
                    "document_paths": ["paper.pdf"],
                    "compact_summary": "compact memo",
                    "summary_result": "should not be passed",
                    "method_result": "should not be passed",
                    "strengths_result": "should not be passed",
                    "limitations_result": "should not be passed",
                    "conclusion_result": "should not be passed",
                }
            )

        self.assertEqual(result["summary_result"], "isolated summary")
        self.assertEqual(
            captured,
            {
                "user_query": "follow-up question",
                "retrieved_context": "ctx",
                "planning_result": "plan",
                "document_path": "paper.pdf",
                "compact_summary": "compact memo",
            },
        )
        self.assertTrue(
            any(
                message.get("content")
                == "summary_subagent: isolated subagent execution completed, result_field=summary_result."
                for message in result["messages"]
            )
        )
        self.assertEqual(len(result["messages"]), 1)


if __name__ == "__main__":
    unittest.main()
