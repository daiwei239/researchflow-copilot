import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes
from app.agents.sub_agents.conclusion_agent import run_conclusion_agent
from app.agents.sub_agents.limitations_agent import run_limitations_agent
from app.agents.sub_agents.method_agent import run_method_agent
from app.agents.sub_agents.reviewer_agent import run_reviewer_agent
from app.agents.sub_agents.strengths_agent import run_strengths_agent
from app.agents.sub_agents.summary_agent import run_summary_agent
from app.skills.internal.report_render_skill.skill import ReportRenderSkill
from app.skills.internal.retrieval_skill.skill import RetrievalSkill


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

        if "摘要总结" in user_text or "论文的摘要" in user_text:
            return _Resp("这是摘要结果。")
        if "核心方法" in user_text:
            return _Resp("这是方法结果。")
        if "关键创新点与优点" in user_text:
            return _Resp("这是优势结果。")
        if "论文的局限" in user_text:
            return _Resp("这是局限结果。")
        if "直接回答当前用户问题" in user_text or "给出结论" in user_text:
            return _Resp("这是结论结果。")
        if "一致性复核" in user_text:
            return _Resp("这是复核结果。")

        return _Resp("默认结果。")


class _Chat:
    def __init__(self):
        self.completions = _Completions()


class _Client:
    def __init__(self):
        self.chat = _Chat()


def _mock_model_client():
    return _Client()


class DocumentRegressionTests(unittest.TestCase):
    def test_retrieval_skill_reuses_followup_context(self):
        result = RetrievalSkill().run(
            user_query="继续分析",
            retrieved_context="history ctx",
            followup_mode=True,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["result"], "history ctx")
        self.assertEqual(result["meta"]["branch"], "reuse_existing_context")

    def test_document_agents_still_return_workflow_fields(self):
        with patch(
            "app.skills.internal.document_agent_impls._build_client",
            _mock_model_client,
        ):
            state = {
                "user_query": "请总结论文",
                "retrieved_context": "mock context",
                "planning_result": "",
                "document_path": None,
                "summary_result": "已有摘要",
                "method_result": "已有方法",
                "strengths_result": "已有优势",
                "limitations_result": "已有局限",
                "conclusion_result": "已有结论",
            }

            self.assertIn("summary_result", run_summary_agent(state))
            self.assertIn("method_result", run_method_agent(state))
            self.assertIn("strengths_result", run_strengths_agent(state))
            self.assertIn("limitations_result", run_limitations_agent(state))
            self.assertIn("conclusion_result", run_conclusion_agent(state))
            self.assertIn("review_result", run_reviewer_agent(state))

    def test_report_render_skill_outputs_paper_style_report(self):
        result = ReportRenderSkill().run(
            task_type="document_analysis",
            summary_result="摘要内容",
            method_result="方法内容",
            strengths_result="优点内容",
            limitations_result="局限内容",
            conclusion_result="结论内容",
            review_result="复核内容",
        )

        report = result["result"]
        self.assertTrue(result["success"])
        self.assertIn("# 论文分析报告", report)
        self.assertIn("## 论文摘要", report)
        self.assertIn("## 核心方法", report)
        self.assertIn("## 优势与亮点", report)
        self.assertIn("## 局限性", report)
        self.assertIn("## 结论与启发", report)
        self.assertIn("## 评审意见", report)

    def test_document_upload_and_followup_flow(self):
        records: list[dict] = []

        def _save_analysis_record(**kwargs):
            record = dict(kwargs)
            record["id"] = len(records) + 1
            records.append(record)
            return record["id"]

        def _get_latest_record_by_session(session_id, task_type=None):
            for record in reversed(records):
                if record.get("session_id") != session_id:
                    continue
                if task_type and record.get("task_type") != task_type:
                    continue
                return record
            return None

        def _get_analysis_record(record_id):
            for record in records:
                if record.get("id") == record_id:
                    return record
            return None

        app = FastAPI()
        app.include_router(routes.router)
        client = TestClient(app)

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
                f"MOCK_CONTEXT for {query} from {document_path}",
                {"mocked": True},
            ),
        ), patch(
            "app.skills.internal.document_agent_impls._build_client",
            _mock_model_client,
        ), patch.object(
            routes,
            "save_analysis_record",
            _save_analysis_record,
        ), patch.object(
            routes,
            "get_latest_record_by_session",
            _get_latest_record_by_session,
        ), patch.object(
            routes,
            "get_analysis_record",
            _get_analysis_record,
        ):
            upload_response = client.post(
                "/analyze-document-upload",
                files={"file": ("paper.pdf", b"%PDF-1.4 mock", "application/pdf")},
                data={
                    "query": "请总结这篇论文的方法、优点、局限并给出结论",
                    "session_id": "sess-doc-1",
                },
            )

            self.assertEqual(upload_response.status_code, 200)
            upload_payload = upload_response.json()
            self.assertEqual(upload_payload["task_type"], "document_analysis")
            self.assertIn("# 论文分析报告", upload_payload["final_report"])
            self.assertEqual(len(records), 1)
            self.assertTrue(records[0]["retrieved_context"].startswith("MOCK_CONTEXT"))
            self.assertTrue(records[0]["summary_result"])
            self.assertTrue(records[0]["method_result"])
            self.assertTrue(records[0]["strengths_result"])
            self.assertTrue(records[0]["limitations_result"])
            self.assertTrue(records[0]["conclusion_result"])
            self.assertTrue(records[0]["review_result"])

            followup_response = client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "继续根据刚才内容回答",
                    "session_id": "sess-doc-1",
                },
            )

            self.assertEqual(followup_response.status_code, 200)
            self.assertEqual(len(records), 2)
            self.assertEqual(records[1]["task_type"], "document_analysis")
            self.assertEqual(records[1]["retrieved_context"], records[0]["retrieved_context"])

            messages = records[1]["messages"]
            self.assertTrue(
                any(
                    message.get("content")
                    == "RetrievalSkill: follow-up mode detected, reusing existing retrieved_context."
                    for message in messages
                )
            )

    def test_document_task_supports_single_item_document_paths(self):
        records: list[dict] = []

        def _save_analysis_record(**kwargs):
            record = dict(kwargs)
            record["id"] = len(records) + 1
            records.append(record)
            return record["id"]

        app = FastAPI()
        app.include_router(routes.router)
        client = TestClient(app)

        with patch(
            "app.skills.internal.retrieval_skill.skill.parse_pdf_text",
            lambda path: "mock single paper text",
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
                f"MOCK_CONTEXT for {document_path}",
                {"mocked": True},
            ),
        ), patch(
            "app.skills.internal.document_agent_impls._build_client",
            _mock_model_client,
        ), patch.object(
            routes,
            "save_analysis_record",
            _save_analysis_record,
        ):
            response = client.post(
                "/analyze",
                json={
                    "task": "document",
                    "query": "请分析单篇论文",
                    "document_paths": ["single.pdf"],
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["task_type"], "document_analysis")
        self.assertEqual(records[0]["task_type"], "document_analysis")


if __name__ == "__main__":
    unittest.main()
