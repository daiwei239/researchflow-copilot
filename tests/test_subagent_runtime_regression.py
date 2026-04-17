import unittest

from app.agents.sub_agents.runtime import (
    SubagentSpec,
    run_subagent_with_input,
    to_workflow_update,
)


class _BoomSkill:
    def run(self, **kwargs):
        raise RuntimeError("boom")


class _EchoSkill:
    def run(self, **kwargs):
        return {
            "success": True,
            "result": kwargs["user_query"],
            "meta": {"messages": [{"role": "system", "content": "echo ok"}]},
            "error": None,
        }


class _ArtifactSkill:
    def run(self, **kwargs):
        return {
            "success": True,
            "result": "artifact-result",
            "meta": {
                "messages": [{"role": "system", "content": "artifact internal"}],
                "artifacts": {"outline": ["a", "b"], "score": 0.9},
                "evidence": [{"source": "ctx", "quote": "evidence text"}],
            },
            "error": None,
        }


class SubagentRuntimeRegressionTests(unittest.TestCase):
    def test_runtime_records_local_context_and_builds_workflow_update(self):
        spec = SubagentSpec(
            agent_name="echo_subagent",
            result_field="summary_result",
            skill_factory=_EchoSkill,
        )

        output = run_subagent_with_input(
            spec,
            input_state={
                "user_query": "hello",
                "compact_summary": "compact memo",
            },
            parent_state={
                "task_type": "document_analysis",
                "document_path": "paper.pdf",
                "document_paths": ["paper.pdf"],
                "followup_mode": True,
            },
        )

        self.assertTrue(output["success"])
        self.assertEqual(output["result"], "hello")
        self.assertEqual(
            output["meta"]["local_context"]["parent_scope"],
            {
                "task_type": "document_analysis",
                "document_path": "paper.pdf",
                "document_paths_count": 1,
                "followup_mode": True,
            },
        )
        self.assertIn("isolated scope", output["meta"]["execution_summary"])
        self.assertEqual(
            output["meta"]["local_memory"]["parent_scope"],
            {
                "task_type": "document_analysis",
                "document_path": "paper.pdf",
                "document_paths_count": 1,
                "followup_mode": True,
            },
        )
        self.assertEqual(
            output["meta"]["local_memory"]["input_memory"]["user_query"],
            "hello",
        )
        self.assertEqual(
            output["meta"]["local_memory"]["result_memory"]["result_preview"],
            "hello",
        )
        self.assertIn("echo_subagent", output["meta"]["local_memory"]["scope_id"])
        self.assertIn(
            "agent=echo_subagent",
            output["meta"]["local_memory"]["reusable_summary"],
        )

        workflow_update = to_workflow_update(output)
        self.assertEqual(workflow_update["summary_result"], "hello")
        self.assertEqual(
            workflow_update["messages"],
            [
                {
                    "role": "system",
                    "content": (
                        "echo_subagent: isolated subagent execution completed, "
                        "result_field=summary_result."
                    ),
                },
            ],
        )
        self.assertEqual(len(workflow_update["subagent_traces"]), 1)
        self.assertEqual(
            workflow_update["subagent_traces"][0]["agent_name"],
            "echo_subagent",
        )
        self.assertNotIn("local_memory", workflow_update)
        self.assertEqual(
            output["meta"]["internal_messages"],
            [{"role": "system", "content": "echo ok"}],
        )

    def test_runtime_isolates_skill_failure(self):
        spec = SubagentSpec(
            agent_name="failing_subagent",
            result_field="method_result",
            skill_factory=_BoomSkill,
        )

        output = run_subagent_with_input(
            spec,
            input_state={"user_query": "x"},
        )

        self.assertFalse(output["success"])
        self.assertEqual(output["result"], "")
        self.assertEqual(output["error"], "boom")
        self.assertEqual(
            output["meta"]["local_memory"]["result_memory"]["error"],
            "boom",
        )
        self.assertEqual(output["meta"]["public_messages"], [
            {
                "role": "system",
                "content": (
                    "failing_subagent: isolated subagent execution failed, "
                    "result_field=method_result."
                ),
            }
        ])
        self.assertTrue(
            any(
                "isolated subagent execution failed: boom" in message.get("content", "")
                for message in output["meta"]["internal_messages"]
            )
        )

    def test_runtime_exposes_artifact_boundary_in_trace(self):
        spec = SubagentSpec(
            agent_name="artifact_subagent",
            result_field="review_result",
            skill_factory=_ArtifactSkill,
        )

        output = run_subagent_with_input(
            spec,
            input_state={"user_query": "inspect artifacts"},
        )

        self.assertEqual(output["meta"]["artifacts"]["score"], 0.9)
        self.assertEqual(len(output["meta"]["evidence"]), 1)
        workflow_update = to_workflow_update(output)
        self.assertEqual(len(workflow_update["subagent_traces"]), 1)
        trace = workflow_update["subagent_traces"][0]
        self.assertEqual(trace["agent_name"], "artifact_subagent")
        self.assertEqual(trace["artifact_keys"], ["outline", "score"])
        self.assertEqual(trace["evidence_count"], 1)


if __name__ == "__main__":
    unittest.main()
