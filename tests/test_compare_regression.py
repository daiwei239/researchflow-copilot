import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes
from app.agents.dispatcher import run_dispatcher_agent
from app.workflow.graph import build_graph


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
        return _Resp("mock summary result")


class _Chat:
    def __init__(self):
        self.completions = _Completions()


class _Client:
    def __init__(self):
        self.chat = _Chat()


def _mock_model_client():
    return _Client()


class CompareRegressionTests(unittest.TestCase):
    def test_dispatcher_still_routes_existing_tasks_and_compare(self):
        self.assertEqual(
            run_dispatcher_agent(
                {
                    "user_query": "analyze a document",
                    "document_path": "a.pdf",
                    "document_paths": None,
                    "source_text": None,
                    "repo_url": None,
                }
            )["task_type"],
            "document_analysis",
        )
        self.assertEqual(
            run_dispatcher_agent(
                {
                    "user_query": "single document paths",
                    "document_path": None,
                    "document_paths": ["a.pdf"],
                    "source_text": None,
                    "repo_url": None,
                }
            )["task_type"],
            "document_analysis",
        )
        self.assertEqual(
            run_dispatcher_agent(
                {
                    "user_query": "github repo",
                    "document_path": None,
                    "document_paths": None,
                    "source_text": None,
                    "repo_url": "https://github.com/a/b",
                }
            )["task_type"],
            "github_analysis",
        )
        self.assertEqual(
            run_dispatcher_agent(
                {
                    "user_query": "jd text",
                    "document_path": None,
                    "document_paths": None,
                    "source_text": "jd text",
                    "repo_url": None,
                }
            )["task_type"],
            "jd_analysis",
        )
        self.assertEqual(
            run_dispatcher_agent(
                {
                    "user_query": "compare documents",
                    "document_path": None,
                    "document_paths": ["a.pdf", "b.pdf"],
                    "source_text": None,
                    "repo_url": None,
                }
            )["task_type"],
            "compare_analysis",
        )

        build_graph()

    def test_document_requires_document_path_or_document_paths(self):
        app = FastAPI()
        app.include_router(routes.router)
        client = TestClient(app)

        response = client.post(
            "/analyze",
            json={
                "task": "document",
                "query": "missing documents",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("document_path or document_paths", response.json()["detail"])

    def test_document_multi_paths_generates_compare_report(self):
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
                    "query": "compare two papers",
                    "document_paths": ["a.pdf", "b.pdf"],
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["task_type"], "compare_analysis")
        self.assertIn("#", payload["final_report"])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["task_type"], "compare_analysis")
        self.assertTrue(
            any(
                message.get("content") == "CompareAnalysisAgent: compare_analysis completed, documents_count=2."
                for message in records[0]["messages"]
            )
        )


if __name__ == "__main__":
    unittest.main()
