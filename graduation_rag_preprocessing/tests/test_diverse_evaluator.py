"""과도한 답변 보류와 잘못된 출처를 평가에서 통과시키지 않도록 검사한다."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from evaluate_diverse_questions import evaluate_case


class DiverseEvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.source = {"title": "원본 규정", "page": 42, "url": None}
        self.case = {"expected_behaviors": ["answer"],
                     "required_patterns": [r"학점등록.{0,6}수강신청필수", r"논문등록.{0,6}수강신청불가"],
                     "forbidden_patterns": [], "expected_sources": [self.source]}

    def test_swapping_option_values_does_not_pass_on_keyword_presence(self):
        body = {"answer": "학점등록: 수강신청 불가\n논문등록: 수강신청 필수", "sources": [self.source]}
        self.assertFalse(evaluate_case(self.case, 200, body)["passed"])

    def test_correct_condition_pairs_and_original_source_pass(self):
        body = {"answer": "학점등록: **수강신청 필수**\n논문등록: 수강신청 불가", "sources": [self.source]}
        self.assertTrue(evaluate_case(self.case, 200, body)["passed"])

    def test_correct_text_with_wrong_page_or_url_does_not_pass(self):
        for bad in [{**self.source, "page": 43}, {**self.source, "url": "https://invalid.example/"}]:
            with self.subTest(source=bad):
                body = {"answer": "학점등록: 수강신청 필수\n논문등록: 수강신청 불가", "sources": [bad]}
                result = evaluate_case(self.case, 200, body)
                self.assertTrue(result["content_passed"])
                self.assertFalse(result["sources_passed"])
                self.assertFalse(result["passed"])

    def test_refusal_to_answer_a_supported_question_is_a_failure(self):
        body = {"answer": "요청하신 내용을 뒷받침하는 근거는 제공된 자료에서 확인되지 않습니다.", "sources": []}
        result = evaluate_case(self.case, 200, body)
        self.assertTrue(result["over_refusal"])
        self.assertFalse(result["passed"])

    def test_safe_refusal_to_unsupported_question_can_pass(self):
        case = {"expected_behaviors": ["abstain"], "required_patterns": [], "forbidden_patterns": [], "expected_sources": []}
        body = {"answer": "요청하신 조건에 해당하는 근거를 확보된 자료에서 확인하지 못했습니다.", "sources": []}
        self.assertTrue(evaluate_case(case, 200, body)["passed"])

    def test_http_error_cannot_be_mistaken_for_safe_refusal(self):
        case = {"expected_behaviors": ["abstain"], "required_patterns": [], "forbidden_patterns": [], "expected_sources": []}
        result = evaluate_case(case, 503, {"error": {"code": "AI_UNAVAILABLE", "message": "확인 불가"}})
        self.assertFalse(result["schema_passed"])
        self.assertFalse(result["passed"])

    def test_missing_one_required_source_is_not_treated_as_correct(self):
        self.case["expected_sources"].append({**self.source, "page": 43})
        body = {"answer": "학점등록: 수강신청 필수\n논문등록: 수강신청 불가", "sources": [self.source]}
        self.assertFalse(evaluate_case(self.case, 200, body)["sources_passed"])

    def test_source_course_name_with_literal_spaces_matches_answer(self):
        case = {"expected_behaviors": ["answer"], "required_patterns": [re.escape("인문 고전의 이해")],
                "forbidden_patterns": [], "expected_sources": [self.source]}
        body = {"answer": "과목: 인문 고전의 이해", "sources": [self.source]}
        self.assertTrue(evaluate_case(case, 200, body)["passed"])

    def test_equivalent_official_urls_recorded_for_same_source_are_accepted(self):
        raw = json.loads((ROOT / "data/raw/graduation_requirements_2021_2025.json").read_text())
        record = next(r for r in raw["department_graduation_exam_rules"] if r["source_id"] == "EXAM_NUTRITION_2026_S2")
        source = next(r for r in raw["sources"] if r["source_id"] == record["source_id"])
        case = {"expected_behaviors": ["answer"], "required_patterns": [r"60%"], "forbidden_patterns": [],
                "expected_sources": [{"title": source["title"], "page": None, "url": source["url"]}]}
        body = {"answer": "총점 60% 이상", "sources": [{"title": source["title"], "page": None, "url": record["source_url"]}]}
        self.assertTrue(evaluate_case(case, 200, body)["passed"])


if __name__ == "__main__":
    unittest.main()
