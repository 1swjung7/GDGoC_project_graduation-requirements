"""HTTP contract + actual structured RAG integration, without external models.

Run: python -m unittest discover -s tests -v
Only external/vector dependencies and selected error paths are mocked.
"""
from __future__ import annotations

import io
import json
import sys
import unittest
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from api import Settings, create_app, map_sources


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(Settings(use_vector=False, ollama_base_url="http://model-server:11434"))
        cls.client = TestClient(cls.app)
        cls.client.__enter__()
        cls.engine = cls.app.state.engine

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def ask(self, **fields):
        return self.client.post("/chat", json=fields)

    def test_backend_contract_uses_real_structured_rag(self):
        response = self.ask(question="졸업하려면 총 몇 학점이 필요해?", year=2023,
                            college="인문과학대학", department="국어국문학과")
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(set(body), {"answer", "sources"})
        self.assertIn("2023학번", body["answer"])
        self.assertIn("130학점", body["answer"])
        self.assertTrue(body["sources"])
        for source in body["sources"]:
            self.assertEqual(set(source), {"title", "page", "url"})
            self.assertIsInstance(source["page"], (int, type(None)))

    def test_question_only_request(self):
        response = self.ask(question="2023학번 인문과학대학 졸업학점 기준은?")
        self.assertEqual(response.status_code, 200)
        self.assertIn("130학점", response.json()["answer"])

    def test_missing_conditions_are_a_normal_answer(self):
        response = self.ask(question="졸업학점 기준은?")
        self.assertEqual(response.status_code, 200)
        self.assertIn("추가 정보", response.json()["answer"])

    def test_optional_null_and_blank_fields(self):
        response = self.ask(question="2023학번 인문과학대학 졸업학점 기준은?",
                            year=None, college="  ", department=None)
        self.assertEqual(response.status_code, 200)
        self.assertIn("130학점", response.json()["answer"])

    def test_conflicting_profile_requests_clarification(self):
        cases = [
            {"question": "2024학번 인문과학대학 졸업학점은?", "year": 2023},
            {"question": "2023학번 인문과학대학 졸업학점은?", "college": "사회과학대학"},
            {"question": "AI융합학부 지정 교양은?", "department": "국어국문학과"},
            {"question": "2021~2025학번 졸업학점은?", "year": 2023},
        ]
        for case in cases:
            with self.subTest(case=case):
                response = self.ask(**case)
                self.assertEqual(response.status_code, 200)
                self.assertIn("서로 다릅니다", response.json()["answer"])
                self.assertEqual(response.json()["sources"], [])

    def test_unknown_college_is_not_dropped(self):
        response = self.ask(question="졸업학점 기준은?", year=2023, college="없는대학")
        self.assertEqual(response.status_code, 200)
        self.assertIn("확인하지 못했습니다", response.json()["answer"])
        self.assertEqual(response.json()["sources"], [])

    def test_unsupported_cohort_is_not_replaced_with_supported_year(self):
        for fields in [
            {"question": "졸업학점 기준은?", "year": 2026, "college": "인문과학대학"},
            {"question": "2026학번 인문과학대학 졸업학점은?"},
        ]:
            with self.subTest(fields=fields):
                response = self.ask(**fields)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("130학점", response.json()["answer"])
                self.assertEqual(response.json()["sources"], [])

    def test_recognition_uses_department_from_profile(self):
        response = self.ask(question="2026학년도 1학기 AZ001500 전공인정돼?", year=2023,
                            college="인문과학대학", department="국어국문학과")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("인문과학대학 국어국문학과", response.json()["answer"])
        self.assertIn("AZ001500", response.json()["answer"])

    def test_unknown_recognition_department_cannot_match_other_departments(self):
        response = self.ask(question="2026학년도 1학기 AZ001500 전공인정돼?", department="없는학과")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["sources"], [])
        self.assertNotIn("찾았습니다", response.json()["answer"])

    def test_academic_year_is_not_admission_year(self):
        response = self.ask(question="2023학년도 1학기 AZ001500 전공인정돼?", year=2025,
                            college="인문과학대학", department="국어국문학과")
        self.assertEqual(response.status_code, 200)
        self.assertIn("2023학년도", response.json()["answer"])
        self.assertIn("확보되어 있지 않습니다", response.json()["answer"])

    def test_invalid_requests_use_400(self):
        cases = [
            {}, {"question": " "}, {"question": None}, {"question": 12},
            {"question": "x" * 4001}, {"question": "졸업학점?", "year": "2023"},
            {"question": "졸업학점?", "year": True}, {"question": "졸업학점?", "year": 23},
            {"question": "졸업학점?", "department": ["국어국문학과"]},
            {"question": "졸업학점?", "unexpected": True},
        ]
        for body in cases:
            with self.subTest(body=body):
                response = self.client.post("/chat", json=body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"]["code"], "INVALID_INPUT")
        response = self.client.post("/chat", content="{", headers={"Content-Type": "application/json"})
        self.assertEqual(response.status_code, 400)

    def test_multiple_pages_are_split_without_losing_citations(self):
        sources = map_sources([
            {"title": "가이드", "page": [16, 17, 16], "url": "https://example.com/guide"},
            {"title": "가이드", "page": "17", "url": "https://example.com/guide"},
            {"title": "공지", "page": None, "url": None},
            {"title": "규정", "page": "36-38", "url": None},
        ])
        self.assertEqual([source.page for source in sources], [16, 17, None, None])
        self.assertIn("36-38", sources[-1].title)

    def test_request_conditions_do_not_leak_between_requests(self):
        def ask_year(year):
            college = "인문과학대학" if year <= 2023 else "인문융합예술대학"
            return self.ask(question="졸업학점 기준은?", year=year,
                            college=college, department="국어국문학과").json()["answer"]
        years = [2021, 2023, 2024, 2025]
        with ThreadPoolExecutor(max_workers=4) as pool:
            answers = list(pool.map(ask_year, years))
        for year, answer in zip(years, answers):
            self.assertIn(f"{year}학번", answer)

    def generated_retrieval(self):
        return {
            "parsed": {"intent": "general_policy", "query": "규정을 설명해줘", "filters": {}},
            "status": "ok", "structured_matches": [], "missing_required": [],
            "vector_evidence": [{"text": "검색된 규정 근거", "metadata": {"section": "global_graduation_conditions", "source_titles": "규정", "source_pages": 12}}],
        }

    def test_generation_calls_configured_ollama_and_returns_answer(self):
        upstream = io.BytesIO(json.dumps({"message": {"content": '{"evidence_ids":["E1"]}'}}).encode())
        with patch.object(self.engine.retriever, "retrieve", return_value=self.generated_retrieval()), \
                patch("rag.urllib.request.urlopen", return_value=upstream) as transport:
            response = self.ask(question="규정을 설명해줘")
        self.assertEqual(response.status_code, 200)
        self.assertIn("검색된 규정 근거", response.json()["answer"])
        self.assertEqual(response.json()["sources"][0]["page"], 12)
        request = transport.call_args.args[0]
        self.assertEqual(request.full_url, "http://model-server:11434/api/chat")
        self.assertIn("검색된 규정 근거", json.loads(request.data)["messages"][1]["content"])
        self.assertEqual(transport.call_args.kwargs["timeout"], 120)

    def test_upstream_connection_and_timeout_errors(self):
        cases = [
            (urllib.error.URLError("connection refused"), 503, "AI_UNAVAILABLE"),
            (TimeoutError(), 504, "AI_TIMEOUT"),
            (urllib.error.URLError(TimeoutError()), 504, "AI_TIMEOUT"),
        ]
        for failure, status, code in cases:
            with self.subTest(status=status), \
                    patch.object(self.engine.retriever, "retrieve", return_value=self.generated_retrieval()), \
                    patch("rag.urllib.request.urlopen", side_effect=failure), \
                    patch("api.logger"):
                response = self.ask(question="규정을 설명해줘")
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["error"]["code"], code)

    def test_unexpected_errors_do_not_expose_internal_details(self):
        with patch.object(self.engine, "answer", side_effect=RuntimeError("private path or secret")), patch("api.logger"):
            response = self.ask(question="졸업학점은?")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("private", response.text)

    def test_full_mode_missing_vector_dependencies_is_503(self):
        with TestClient(create_app(Settings(use_vector=True))) as client:
            with patch.object(client.app.state.engine, "vector_ready", return_value=False), patch("api.logger"):
                response = client.post("/chat", json={"question": "졸업학점은?"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "AI_UNAVAILABLE")

    def test_full_vector_pipeline_connects_retrieval_to_generation(self):
        with TestClient(create_app(Settings(use_vector=True))) as client:
            engine = client.app.state.engine
            upstream = io.BytesIO(json.dumps({"message": {"content": '{"evidence_ids":["E1"]}'}}).encode())
            with patch.object(engine, "vector_ready", return_value=True), \
                    patch.dict(engine.retriever.raw, {"global_graduation_conditions": []}), \
                    patch.object(engine.retriever, "_vector_search", return_value=self.generated_retrieval()["vector_evidence"]) as vector, \
                    patch("rag.urllib.request.urlopen", return_value=upstream):
                response = client.post("/chat", json={"question": "학사 규정을 설명해줘"})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertIn("검색된 규정 근거", response.json()["answer"])
            vector.assert_called_once()
            self.assertEqual(response.json()["sources"][0]["page"], 12)

    def test_health_checks_model_presence_at_configured_url(self):
        upstream = io.BytesIO(json.dumps({"models": [{"name": "qwen3:0.6b"}]}).encode())
        with patch("api.urllib.request.urlopen", return_value=upstream) as transport:
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ollama_ready"])
        self.assertEqual(transport.call_args.args[0], "http://model-server:11434/api/tags")

    def test_health_reports_degraded_and_ready(self):
        for ollama_ready, expected_status in [(False, 503), (True, 200)]:
            with self.subTest(ollama_ready=ollama_ready), \
                    patch.object(self.engine, "ollama_ready", return_value=ollama_ready):
                response = self.client.get("/health")
                self.assertEqual(response.status_code, expected_status)
                self.assertIsNone(response.json()["vector_ready"])
                self.assertEqual(response.json()["ollama_ready"], ollama_ready)

    def test_settings_reject_invalid_environment(self):
        for setting in [{"RAG_USE_VECTOR": "maybe"}, {"RAG_TOP_K": "0"}, {"OLLAMA_TIMEOUT_SECONDS": "0"}]:
            with self.subTest(setting=setting), patch.dict("os.environ", setting, clear=True):
                with self.assertRaises(ValueError):
                    Settings.from_env()

    def test_openapi_documents_backend_contract(self):
        document = self.client.get("/openapi.json").json()
        operation = document["paths"]["/chat"]["post"]
        self.assertIn("400", operation["responses"])
        self.assertNotIn("422", operation["responses"])
        self.assertEqual(set(document["components"]["schemas"]["ChatResponse"]["properties"]), {"answer", "sources"})


if __name__ == "__main__":
    unittest.main()
