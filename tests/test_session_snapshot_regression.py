import os
import unittest
import shutil
from uuid import uuid4
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes
from app.storage.history_store import init_history_db


class _Msg:
    def __init__(self, content: str):
        self.content = content


class _Choice:
    def __init__(self, content: str):
        self.message = _Msg(content)


class _Resp:
    def __init__(self, content: str):
        self.choices = [_Choice(content)]


class _Completions:
    def create(self, model, messages, temperature):
        user_text = messages[-1]["content"]

        if "核心方法" in user_text:
            return _Resp("mock method result")
        if "创新点" in user_text or "优点" in user_text:
            return _Resp("mock strengths result")
        if "局限" in user_text:
            return _Resp("mock limitations result")
        if "直接回答" in user_text or "当前问题" in user_text:
            return _Resp("mock conclusion result")
        if "复核" in user_text or "一致性" in user_text:
            return _Resp("mock review result")
        return _Resp("mock summary result")


class _Chat:
    def __init__(self):
        self.completions = _Completions()


class _DocumentClient:
    def __init__(self):
        self.chat = _Chat()


def _mock_document_model_client():
    return _DocumentClient()


class _GithubChatCompletions:
    def create(self, model, messages, temperature):
        return _Resp(
            """
            {
              "project_summary": "mock project summary",
              "tech_stack": "python, fastapi",
              "agent_features": "workflow + memory",
              "learning_value": "good for learning",
              "resume_value": "good for resume",
              "limitations": "mock github limitations",
              "highlights": ["highlight a", "highlight b", "highlight c"],
              "interview_points": ["point a", "point b", "point c"],
              "improvement_directions": ["improve a", "improve b", "improve c"],
              "difficulty_level": "medium",
              "suitable_for": "backend learners"
            }
            """.strip()
        )


class _GithubChat:
    def __init__(self):
        self.completions = _GithubChatCompletions()


class _GithubOpenAIClient:
    def __init__(self, *args, **kwargs):
        self.chat = _GithubChat()


class SessionSnapshotRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = os.path.join(os.getcwd(), "test_artifacts", f"session_snapshot_{uuid4().hex}")
        os.makedirs(self.temp_dir, exist_ok=True)
        os.environ["HISTORY_DB_PATH"] = os.path.join(self.temp_dir, "history.db")
        os.environ["UPLOAD_DIR"] = os.path.join(self.temp_dir, "uploads")
        os.environ["COMPACT_ENABLED"] = "true"
        os.environ["COMPACT_TRIGGER_BY_MESSAGE_COUNT"] = "50"
        os.environ["COMPACT_TRIGGER_BY_TURN_COUNT"] = "10"
        os.environ["COMPACT_MAX_HISTORY_MESSAGES"] = "2"
        os.environ["COMPACT_SUMMARY_MAX_CHARS"] = "1200"
        init_history_db()

        app = FastAPI()
        app.include_router(routes.router)
        self.client = TestClient(app)
        self.records: list[dict] = []

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _save_analysis_record(self, **kwargs):
        record = dict(kwargs)
        record["id"] = len(self.records) + 1
        self.records.append(record)
        return record["id"]

    def test_document_snapshot_and_followup_restore(self):
        with patch(
            "app.skills.internal.retrieval_skill.skill.parse_pdf_text",
            lambda path: "mock full paper text",
        ), patch(
            "app.skills.internal.retrieval_skill.skill.analyze_text_quality",
            lambda text: {
                "is_suspicious": False,
                "reason": "ok",
                "score": 1.0,
                "stats": {
                    "length": len(text),
                    "token_count": 4,
                    "suspicious_token_ratio": 0.0,
                    "uppercase_ratio": 0.0,
                    "chinese_ratio": 0.0,
                },
            },
        ), patch(
            "app.skills.internal.retrieval_skill.skill.build_retrieved_context",
            lambda query, text, document_path: (
                f"SNAPSHOT_CONTEXT::{document_path}",
                {"mocked": True},
            ),
        ), patch(
            "app.skills.internal.document_agent_impls._build_client",
            _mock_document_model_client,
        ), patch.object(
            routes,
            "save_analysis_record",
            self._save_analysis_record,
        ):
            first_response = self.client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "请总结这篇论文",
                    "document_path": "paper-a.pdf",
                    "session_id": "sess-doc-snapshot",
                },
            )

            self.assertEqual(first_response.status_code, 200)

            snapshot_response = self.client.get("/sessions/sess-doc-snapshot/snapshot")
            self.assertEqual(snapshot_response.status_code, 200)
            snapshot_payload = snapshot_response.json()
            self.assertEqual(snapshot_payload["active_task_type"], "document_analysis")
            self.assertEqual(snapshot_payload["active_mode"], "single_document")
            self.assertGreater(snapshot_payload["subagent_trace_count"], 0)
            self.assertEqual(
                snapshot_payload["active_state_json"]["document_path"],
                "paper-a.pdf",
            )
            self.assertEqual(
                snapshot_payload["active_state_json"]["retrieved_context"],
                "SNAPSHOT_CONTEXT::paper-a.pdf",
            )

            subagent_response = self.client.get("/sessions/sess-doc-snapshot/subagents")
            self.assertEqual(subagent_response.status_code, 200)
            subagent_payload = subagent_response.json()
            self.assertTrue(subagent_payload["subagent_traces"])
            self.assertTrue(subagent_payload["subagent_memory"])
            first_scope_id = subagent_payload["subagent_traces"][0]["scope_id"]
            self.assertTrue(first_scope_id)

            trace_response = self.client.get(
                f"/sessions/sess-doc-snapshot/subagents/{first_scope_id}"
            )
            self.assertEqual(trace_response.status_code, 200)
            trace_payload = trace_response.json()
            self.assertEqual(trace_payload["trace"]["scope_id"], first_scope_id)
            self.assertIn("local_memory", trace_payload["trace"])

            followup_response = self.client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "继续回答这篇论文的 follow-up",
                    "session_id": "sess-doc-snapshot",
                },
            )

            self.assertEqual(followup_response.status_code, 200)
            self.assertEqual(self.records[-1]["retrieved_context"], "SNAPSHOT_CONTEXT::paper-a.pdf")
            self.assertTrue(
                any(
                    message.get("content")
                    == "RetrievalSkill: follow-up mode detected, reusing existing retrieved_context."
                    for message in self.records[-1]["messages"]
                )
            )

    def test_github_snapshot_and_followup_restore(self):
        with patch(
            "app.agents.github_analysis_agent.GithubFetchSkill.run",
            lambda self, repo_url: {
                "success": True,
                "result": {
                    "repo_readme": "mock readme",
                    "repo_tree": "mock tree",
                    "repo_dependency_text": "mock dependency",
                    "repo_config_text": "mock config",
                },
                "meta": {},
                "error": None,
            },
        ), patch(
            "app.agents.github_analysis_agent.OpenAI",
            _GithubOpenAIClient,
        ), patch.object(
            routes,
            "save_analysis_record",
            self._save_analysis_record,
        ):
            first_response = self.client.post(
                "/analyze",
                json={
                    "task": "github",
                    "query": "分析这个仓库",
                    "repo_url": "https://github.com/example/repo",
                    "session_id": "sess-github-snapshot",
                },
            )

            self.assertEqual(first_response.status_code, 200)

            snapshot_response = self.client.get("/sessions/sess-github-snapshot/snapshot")
            self.assertEqual(snapshot_response.status_code, 200)
            snapshot_payload = snapshot_response.json()
            self.assertEqual(snapshot_payload["active_task_type"], "github_analysis")
            self.assertEqual(snapshot_payload["active_mode"], "github_analysis")
            self.assertEqual(
                snapshot_payload["active_state_json"]["repo_readme"],
                "mock readme",
            )

            followup_response = self.client.post(
                "/analyze",
                json={
                    "task": "github",
                    "query": "继续基于当前 session 做 follow-up",
                    "session_id": "sess-github-snapshot",
                },
            )

            self.assertEqual(followup_response.status_code, 200)
            self.assertEqual(self.records[-1]["repo_url"], "https://github.com/example/repo")
            self.assertEqual(self.records[-1]["repo_readme"], "mock readme")
            self.assertEqual(self.records[-1]["repo_tree"], "mock tree")
            self.assertEqual(self.records[-1]["repo_dependency_text"], "mock dependency")
            self.assertEqual(self.records[-1]["repo_config_text"], "mock config")

    def test_compare_snapshot_endpoint_after_first_run(self):
        with patch(
            "app.skills.internal.retrieval_skill.skill.parse_pdf_text",
            lambda path: f"mock full text for {path}",
        ), patch(
            "app.skills.internal.retrieval_skill.skill.analyze_text_quality",
            lambda text: {
                "is_suspicious": False,
                "reason": "ok",
                "score": 1.0,
                "stats": {
                    "length": len(text),
                    "token_count": 4,
                    "suspicious_token_ratio": 0.0,
                    "uppercase_ratio": 0.0,
                    "chinese_ratio": 0.0,
                },
            },
        ), patch(
            "app.skills.internal.retrieval_skill.skill.build_retrieved_context",
            lambda query, text, document_path: (
                f"COMPARE_CONTEXT::{document_path}",
                {"mocked": True},
            ),
        ), patch(
            "app.skills.internal.document_agent_impls._build_client",
            _mock_document_model_client,
        ), patch.object(
            routes,
            "save_analysis_record",
            self._save_analysis_record,
        ):
            response = self.client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "对比两篇论文的核心方法",
                    "document_paths": ["doc-1.pdf", "doc-2.pdf"],
                    "session_id": "sess-compare-snapshot",
                },
            )

            self.assertEqual(response.status_code, 200)

            snapshot_response = self.client.get("/sessions/sess-compare-snapshot/snapshot")
            self.assertEqual(snapshot_response.status_code, 200)
            snapshot_payload = snapshot_response.json()
            self.assertEqual(snapshot_payload["active_task_type"], "compare_analysis")
            self.assertEqual(snapshot_payload["active_mode"], "multi_document_compare")
            self.assertEqual(
                snapshot_payload["current_document_paths"],
                ["doc-1.pdf", "doc-2.pdf"],
            )
            self.assertEqual(
                snapshot_payload["active_state_json"]["document_paths"],
                ["doc-1.pdf", "doc-2.pdf"],
            )
            self.assertTrue(
                snapshot_payload["active_state_json"]["compare_summary_result"]
            )
            self.assertTrue(
                snapshot_payload["active_state_json"]["compare_dimensions_result"]
            )
            self.assertTrue(
                snapshot_payload["active_state_json"]["compare_conclusion_result"]
            )

            followup_response = self.client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "继续基于当前 session 做多文档 follow-up",
                    "session_id": "sess-compare-snapshot",
                },
            )

            self.assertEqual(followup_response.status_code, 200)
            self.assertEqual(self.records[-1]["task_type"], "compare_analysis")

    def test_short_session_does_not_trigger_compact(self):
        with patch(
            "app.skills.internal.retrieval_skill.skill.parse_pdf_text",
            lambda path: "mock full paper text",
        ), patch(
            "app.skills.internal.retrieval_skill.skill.analyze_text_quality",
            lambda text: {
                "is_suspicious": False,
                "reason": "ok",
                "score": 1.0,
                "stats": {
                    "length": len(text),
                    "token_count": 4,
                    "suspicious_token_ratio": 0.0,
                    "uppercase_ratio": 0.0,
                    "chinese_ratio": 0.0,
                },
            },
        ), patch(
            "app.skills.internal.retrieval_skill.skill.build_retrieved_context",
            lambda query, text, document_path: (
                f"CTX::{document_path}",
                {"mocked": True},
            ),
        ), patch(
            "app.skills.internal.document_agent_impls._build_client",
            _mock_document_model_client,
        ):
            response = self.client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "短会话测试",
                    "document_path": "short-paper.pdf",
                    "session_id": "sess-no-compact",
                },
            )

        self.assertEqual(response.status_code, 200)
        compact_response = self.client.get("/sessions/sess-no-compact/compact")
        self.assertEqual(compact_response.status_code, 200)
        compact_payload = compact_response.json()
        self.assertEqual(compact_payload["compact_summary_text"], "")
        self.assertEqual(compact_payload["compacted_history_json"], [])

    def test_session_can_hold_snapshot_and_compact_summary_together(self):
        os.environ["COMPACT_TRIGGER_BY_MESSAGE_COUNT"] = "2"
        os.environ["COMPACT_TRIGGER_BY_TURN_COUNT"] = "2"

        with patch(
            "app.skills.internal.retrieval_skill.skill.parse_pdf_text",
            lambda path: "mock full paper text",
        ), patch(
            "app.skills.internal.retrieval_skill.skill.analyze_text_quality",
            lambda text: {
                "is_suspicious": False,
                "reason": "ok",
                "score": 1.0,
                "stats": {
                    "length": len(text),
                    "token_count": 4,
                    "suspicious_token_ratio": 0.0,
                    "uppercase_ratio": 0.0,
                    "chinese_ratio": 0.0,
                },
            },
        ), patch(
            "app.skills.internal.retrieval_skill.skill.build_retrieved_context",
            lambda query, text, document_path: (
                f"CTX::{document_path}",
                {"mocked": True},
            ),
        ), patch(
            "app.skills.internal.document_agent_impls._build_client",
            _mock_document_model_client,
        ):
            first_response = self.client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "第一轮文档分析",
                    "document_path": "compact-paper.pdf",
                    "session_id": "sess-compact-doc",
                },
            )
            second_response = self.client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "第二轮 follow-up",
                    "session_id": "sess-compact-doc",
                },
            )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        snapshot_response = self.client.get("/sessions/sess-compact-doc/snapshot")
        compact_response = self.client.get("/sessions/sess-compact-doc/compact")
        self.assertEqual(snapshot_response.status_code, 200)
        self.assertEqual(compact_response.status_code, 200)

        snapshot_payload = snapshot_response.json()
        compact_payload = compact_response.json()
        self.assertEqual(snapshot_payload["active_mode"], "single_document")
        self.assertEqual(snapshot_payload["current_document_paths"], ["compact-paper.pdf"])
        self.assertTrue(compact_payload["compact_summary_text"])
        self.assertGreaterEqual(len(compact_payload["compacted_history_json"]), 0)

        third_response = self.client.post(
            "/analyze",
            json={
                "task": "document",
                "query": "第三轮 follow-up 使用 compact",
                "session_id": "sess-compact-doc",
            },
        )
        self.assertEqual(third_response.status_code, 200)

        last_record = self.client.get("/sessions/sess-compact-doc/compact").json()
        self.assertIn("task_type=document_analysis", last_record["compact_summary_text"])

    def test_github_followup_keeps_artifact_reuse_with_compact(self):
        os.environ["COMPACT_TRIGGER_BY_MESSAGE_COUNT"] = "2"
        os.environ["COMPACT_TRIGGER_BY_TURN_COUNT"] = "2"

        with patch(
            "app.agents.github_analysis_agent.GithubFetchSkill.run",
            lambda self, repo_url: {
                "success": True,
                "result": {
                    "repo_readme": "mock readme",
                    "repo_tree": "mock tree",
                    "repo_dependency_text": "mock dependency",
                    "repo_config_text": "mock config",
                },
                "meta": {},
                "error": None,
            },
        ), patch(
            "app.agents.github_analysis_agent.OpenAI",
            _GithubOpenAIClient,
        ):
            first_response = self.client.post(
                "/analyze",
                json={
                    "task": "github",
                    "query": "第一次 github 分析",
                    "repo_url": "https://github.com/example/compact-repo",
                    "session_id": "sess-compact-github",
                },
            )
            second_response = self.client.post(
                "/analyze",
                json={
                    "task": "github",
                    "query": "第二次 github follow-up",
                    "session_id": "sess-compact-github",
                },
            )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        snapshot_payload = self.client.get("/sessions/sess-compact-github/snapshot").json()
        compact_payload = self.client.get("/sessions/sess-compact-github/compact").json()
        self.assertEqual(snapshot_payload["active_task_type"], "github_analysis")
        self.assertEqual(snapshot_payload["active_state_json"]["repo_readme"], "mock readme")
        self.assertTrue(compact_payload["compact_summary_text"])


if __name__ == "__main__":
    unittest.main()
