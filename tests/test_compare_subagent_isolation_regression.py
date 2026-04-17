import unittest
from unittest.mock import patch

from app.agents.compare_analysis_agent import run_compare_analysis_agent


class CompareSubagentIsolationRegressionTests(unittest.TestCase):
    def test_compare_agent_passes_minimal_inputs_to_skills(self):
        retrieval_calls: list[dict] = []
        summary_calls: list[dict] = []
        method_calls: list[dict] = []
        compare_summary_calls: list[dict] = []
        compare_dimensions_calls: list[dict] = []
        compare_conclusion_calls: list[dict] = []

        def _fake_retrieval_run(self, **kwargs):
            retrieval_calls.append(kwargs)
            return {"success": True, "result": "ctx-a", "meta": {"messages": []}, "error": None}

        def _fake_summary_run(self, **kwargs):
            summary_calls.append(kwargs)
            return {"success": True, "result": "summary-a", "meta": {"messages": []}, "error": None}

        def _fake_method_run(self, **kwargs):
            method_calls.append(kwargs)
            return {"success": True, "result": "method-a", "meta": {"messages": []}, "error": None}

        def _fake_compare_summary_run(self, **kwargs):
            compare_summary_calls.append(kwargs)
            return {
                "success": True,
                "result": "compare summary",
                "meta": {"messages": []},
                "error": None,
            }

        def _fake_compare_dimensions_run(self, **kwargs):
            compare_dimensions_calls.append(kwargs)
            return {
                "success": True,
                "result": "compare dimensions",
                "meta": {"messages": []},
                "error": None,
            }

        def _fake_compare_conclusion_run(self, **kwargs):
            compare_conclusion_calls.append(kwargs)
            return {
                "success": True,
                "result": "compare conclusion",
                "meta": {"messages": []},
                "error": None,
            }

        state = {
            "user_query": "compare these papers",
            "document_paths": ["a.pdf", "b.pdf"],
            "compact_summary": "recent compact context",
            "repo_url": "should-not-leak",
            "retrieved_context": "parent-ctx-should-not-leak",
            "summary_result": "parent-summary-should-not-leak",
        }

        with patch(
            "app.agents.compare_analysis_agent.RetrievalSkill.run",
            _fake_retrieval_run,
        ), patch(
            "app.agents.compare_analysis_agent.SummarySkill.run",
            _fake_summary_run,
        ), patch(
            "app.agents.compare_analysis_agent.MethodSkill.run",
            _fake_method_run,
        ), patch(
            "app.agents.compare_analysis_agent.CompareSummarySkill.run",
            _fake_compare_summary_run,
        ), patch(
            "app.agents.compare_analysis_agent.CompareDimensionsSkill.run",
            _fake_compare_dimensions_run,
        ), patch(
            "app.agents.compare_analysis_agent.CompareConclusionSkill.run",
            _fake_compare_conclusion_run,
        ):
            result = run_compare_analysis_agent(state)

        self.assertEqual(
            retrieval_calls[0],
            {
                "user_query": "compare these papers",
                "document_path": "a.pdf",
                "retrieved_context": "",
                "followup_mode": False,
            },
        )
        self.assertEqual(
            set(summary_calls[0].keys()),
            {
                "user_query",
                "document_path",
                "retrieved_context",
                "planning_result",
                "compact_summary",
            },
        )
        self.assertEqual(summary_calls[0]["compact_summary"], "recent compact context")
        self.assertNotIn("repo_url", summary_calls[0])
        self.assertNotIn("summary_result", summary_calls[0])

        self.assertEqual(
            set(method_calls[0].keys()),
            {
                "user_query",
                "document_path",
                "retrieved_context",
                "planning_result",
                "compact_summary",
            },
        )
        self.assertEqual(
            compare_summary_calls[0],
            {
                "document_results": [
                    {
                        "title": "Document 1",
                        "document_path": "a.pdf",
                        "summary_result": "summary-a",
                        "method_result": "method-a",
                    },
                    {
                        "title": "Document 2",
                        "document_path": "b.pdf",
                        "summary_result": "summary-a",
                        "method_result": "method-a",
                    },
                ]
            },
        )
        self.assertEqual(set(compare_dimensions_calls[0].keys()), {"document_results"})
        self.assertEqual(
            set(compare_conclusion_calls[0].keys()),
            {
                "user_query",
                "document_results",
                "compare_summary_result",
                "compare_dimensions_result",
            },
        )

        self.assertEqual(result["compare_summary_result"], "compare summary")
        self.assertEqual(result["compare_dimensions_result"], "compare dimensions")
        self.assertEqual(result["compare_conclusion_result"], "compare conclusion")
        self.assertTrue(
            any(
                message.get("content")
                == "compare_summary_subagent: isolated subagent execution completed, result_field=compare_summary_result."
                for message in result["messages"]
            )
        )
        self.assertTrue(
            any(
                message.get("content")
                == "CompareAnalysisAgent: isolated parallel document workers completed, documents_count=2."
                for message in result["messages"]
            )
        )
        self.assertTrue(
            any(
                message.get("content")
                == "CompareAnalysisAgent: compare_analysis completed, documents_count=2."
                for message in result["messages"]
            )
        )


if __name__ == "__main__":
    unittest.main()
