"""Exercise real policy records and reject the observed misleading answers."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from api import map_sources
from rag import build_answer
from retriever import GraduationRetriever
from source_formatter import SourceFormatter
from scripts.validate_local_rag import evaluate_policy_case


class RegistrationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.retriever = GraduationRetriever(ROOT)
        self.formatter = SourceFormatter(ROOT)
        self.cases = {case["id"]: case for case in map(json.loads, (ROOT / "data/tests/policy_questions.jsonl").read_text().splitlines())}

    def answer(self, case_id):
        question = self.cases[case_id]["question"]
        retrieval = self.retriever.retrieve(question, structured_only=True)
        result = build_answer(question, retrieval, self.formatter)
        return {"answer": result["answer"], "sources": [source.model_dump() for source in map_sources(result["sources"])]}

    def test_registration_conditions_and_comparisons_use_real_records_without_generation(self):
        with patch("rag.call_ollama", side_effect=AssertionError("Registration facts must not be generated")):
            for case_id, case in self.cases.items():
                if case_id == "G003":
                    continue
                with self.subTest(case_id=case_id):
                    self.assertTrue(evaluate_policy_case(case, self.answer(case_id))["passed"])

    def test_missing_option_is_disclosed_without_guessing(self):
        self.retriever.raw["graduation_registration_options"] = [
            row for row in self.retriever.raw["graduation_registration_options"] if row["type"] == "학점등록"]
        response = self.answer("G002")
        self.assertIn("논문·인증등록(수료생): 제공된 자료에서 확인되지 않습니다", response["answer"])
        self.assertNotIn("수강신청 불가", response["answer"])
        self.assertFalse(evaluate_policy_case(self.cases["G002"], response)["passed"])

    def test_missing_duration_does_not_invent_four_attempts(self):
        for row in self.retriever.raw["graduation_registration_options"]:
            row.pop("duration", None)
        response = self.answer("G001")
        self.assertNotIn("4회", response["answer"])
        self.assertIn("유예 기간: 제공된 자료에서 확인되지 않습니다", response["answer"])

    def test_updated_policy_value_is_rendered_from_record(self):
        for row in self.retriever.raw["graduation_registration_options"]:
            if row["type"] == "학사학위취득 유예":
                row["duration"] = "검증용 변경 기간"
        response = self.answer("G001")
        self.assertIn("검증용 변경 기간", response["answer"])
        self.assertNotIn("4회", response["answer"])

    def test_cpr_rule_and_scope_are_returned_without_generation(self):
        with patch("rag.call_ollama", side_effect=AssertionError("CPR facts must not be generated")):
            response = self.answer("G003")
        self.assertIn("2017년 8월 이후", response["answer"])
        self.assertIn("교직", response["answer"])
        self.assertNotIn("졸업논문", response["answer"])
        self.assertNotIn("교직중복인정", response["answer"])
        self.assertTrue(evaluate_policy_case(self.cases["G003"], response)["passed"])

    def test_previous_incorrect_generated_answers_are_rejected(self):
        report = json.loads((ROOT / "data/tests/local_rag_validation_before_policy_fix.json").read_text())
        for old in report["cases"]:
            if old["id"] in {"G001", "G002", "G003"}:
                with self.subTest(case=old["id"]):
                    self.assertFalse(evaluate_policy_case(self.cases[old["id"]], old["response"])["passed"])

    def test_swapped_registration_values_are_rejected_even_when_all_keywords_exist(self):
        response = {"answer": "학점등록: 수강신청 불가\n논문·인증등록(수료생): 수강신청 필수",
                    "sources": self.cases["G002"]["expected_sources"]}
        self.assertFalse(evaluate_policy_case(self.cases["G002"], response)["passed"])

    def test_wrong_eligibility_is_rejected_even_with_correct_count(self):
        response = self.answer("G001")
        response["answer"] = response["answer"].replace("모든 졸업요건을 충족", "졸업학점이 부족")
        self.assertIn("4회", response["answer"])
        self.assertFalse(evaluate_policy_case(self.cases["G001"], response)["passed"])

    def test_unrelated_source_is_rejected(self):
        response = self.answer("G002")
        response["sources"].append({"title": "졸업논문 시행세칙", "page": None, "url": None})
        self.assertFalse(evaluate_policy_case(self.cases["G002"], response)["passed"])


if __name__ == "__main__":
    unittest.main()
