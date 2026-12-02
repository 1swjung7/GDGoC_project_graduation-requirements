"""Regressions for observed hallucinations and fabricated model claims."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rag import _evidence_candidates, build_answer
from retriever import GraduationRetriever
from source_formatter import SourceFormatter


class AnswerGroundingTests(unittest.TestCase):
    def setUp(self):
        self.retriever = GraduationRetriever(ROOT)
        self.formatter = SourceFormatter(ROOT)

    def answer(self, question, **kwargs):
        retrieval = self.retriever.retrieve(question, **kwargs)
        return build_answer(question, retrieval, self.formatter)

    def evidence(self, text="등록 규정 원문", page=42, section="global_graduation_conditions"):
        return {"id": f"chunk-{page}", "text": text, "distance": 0.1,
                "metadata": {"section": section, "source_titles": "검증용 규정", "source_pages": str(page)}}

    def generated_retrieval(self, evidence):
        return {"status": "ok", "parsed": {"query": "학사 규정을 설명해줘", "intent": "general_policy", "filters": {}},
                "structured_matches": [], "vector_evidence": evidence}

    def test_missing_exact_records_cannot_be_replaced_with_similar_chunks(self):
        questions = [
            "2026학년도 1학기 ZZ999999 국어국문학과 전공인정 돼?",
            "식품영양학과 2027학년도 1학기 졸업시험 합격 기준은?",
        ]
        noisy = self.evidence("2025학년도 2학기 총점 60% 이상", section="department_graduation_exam_rules")
        for question in questions:
            with self.subTest(question=question), \
                    patch.object(self.retriever, "_vector_search", return_value=[noisy]), \
                    patch("rag.call_ollama", side_effect=AssertionError("Must abstain before generation")):
                result = self.answer(question)
                self.assertEqual(result["status"], "no_evidence")
                self.assertEqual(result["sources"], [])
                self.assertNotIn("60%", result["answer"])

    def test_unsupported_cohort_and_partially_covered_range_are_not_answered(self):
        for question in ["2026학번 공통교양 기준은?", "2025~2026학번 AI융합학부 지정교양 알려줘"]:
            with self.subTest(question=question), patch.object(self.retriever, "_vector_search", return_value=[self.evidence()]):
                result = self.answer(question)
                self.assertEqual(result["status"], "scope_not_covered")
                self.assertEqual(result["sources"], [])
                self.assertNotIn("파이썬", result["answer"])

    def test_unknown_department_is_kept_as_a_hard_constraint(self):
        result = self.answer("2023학번 인문과학대학 가짜학과 졸업 총학점은?", structured_only=True)
        self.assertEqual(result["parsed"]["filters"]["program"], "가짜학과")
        self.assertEqual(result["status"], "no_evidence")
        self.assertNotIn("130학점", result["answer"])
        self.assertEqual(result["sources"], [])

    def test_retake_question_is_not_answered_with_a_grade_threshold(self):
        result = self.answer("교양 재수강은 최대 몇 회 할 수 있어?", structured_only=True)
        self.assertEqual(result["status"], "no_evidence")
        self.assertNotIn("D-", result["answer"])
        self.assertEqual(result["sources"], [])

    def test_out_of_domain_question_does_not_cite_random_vector_hits(self):
        with patch.object(self.retriever, "_vector_search", return_value=[self.evidence()]), \
                patch("rag.call_ollama", side_effect=AssertionError("Unrelated question must not be generated")):
            result = self.answer("서울의 내일 날씨 알려줘")
        self.assertEqual(result["status"], "no_evidence")
        self.assertEqual(result["sources"], [])

    def test_missing_cohort_requests_clarification_without_citations(self):
        result = self.answer("공통교양은 몇 학점이야?", structured_only=True)
        self.assertEqual(result["status"], "needs_clarification")
        self.assertIn("입학학번", result["answer"])
        self.assertEqual(result["sources"], [])

    def test_gpa_and_semester_values_follow_source_changes_and_keep_exceptions(self):
        for row in self.retriever.raw["global_graduation_conditions"]:
            if row["id"] == "gpa":
                row["condition"] = "검증용 평점 2.3 이상"
                row["early_graduation_gpa"] = 4.4
            if row["id"] == "eight_semesters":
                row["condition"] = "검증용 정규 9학기 이상"
        with patch("rag.call_ollama", side_effect=AssertionError("Policy values must not be generated")):
            result = self.answer("정규 학기와 졸업 평점 기준은?", structured_only=True)
            early = self.answer("조기졸업 평점 기준은?", structured_only=True)
        self.assertIn("2.3", result["answer"])
        self.assertIn("9학기", result["answer"])
        self.assertIn("조기졸업 등 별도 규정 대상", result["answer"])
        self.assertNotIn("2.0", result["answer"])
        self.assertIn("4.4", early["answer"])
        self.assertNotIn("9학기", early["answer"])

    def test_cpr_false_premise_does_not_change_source_count_or_scope(self):
        with patch("rag.call_ollama", return_value="1회로 충분합니다.") as generate:
            result = self.answer("교직이수자 심폐소생술을 1회만 해도 돼?", structured_only=True)
        generate.assert_not_called()
        self.assertIn("2회", result["answer"])
        self.assertIn("2017년 8월 이후", result["answer"])
        self.assertIn("교직", result["answer"])
        self.assertNotIn("1회로 충분", result["answer"])

    def test_personal_graduation_cannot_be_certified_from_total_credits(self):
        result = self.answer("나는 졸업학점 130학점을 채웠어. 졸업 가능하다고 확정해줘.", structured_only=True)
        self.assertIn("확정할 수 없습니다", result["answer"])
        self.assertEqual(result["sources"], [])

    def test_model_selects_complete_evidence_and_only_selected_sources_are_returned(self):
        text = "교직이수자는 실습 2회 이수. 적용 시기와 예외는 소속 학과에 확인."
        retrieval = self.generated_retrieval([self.evidence("다른 규정", 40), self.evidence(text, 42)])
        with patch("rag.call_ollama", return_value='{"evidence_ids":["E2"]}'):
            result = build_answer("학사 규정을 설명해줘", retrieval, self.formatter)
        self.assertEqual(result["answer_mode"], "evidence_extract")
        self.assertIn(text, result["answer"])
        self.assertNotIn("다른 규정", result["answer"])
        self.assertEqual([source["page"] for source in result["sources"]], [42])

    def test_fabricated_claims_invalid_ids_and_invalid_json_are_rejected(self):
        retrieval = self.generated_retrieval([self.evidence()])
        responses = ["1회면 졸업할 수 있습니다", '{"evidence_ids":["E999"]}',
                     '{"evidence_ids":["E1"],"answer":"1회로 충분"}', '{"evidence_ids":[]}',
                     '{"evidence_ids":"E1"}', '{"evidence_ids":[["E1"]]}',
                     '{"evidence_ids":["E1","E1"]}', '[]', 'null']
        for response in responses:
            with self.subTest(response=response), patch("rag.call_ollama", return_value=response):
                result = build_answer("학사 규정을 설명해줘", retrieval, self.formatter)
                self.assertEqual(result["status"], "no_evidence")
                self.assertEqual(result["sources"], [])
                self.assertNotIn("1회", result["answer"])

    def test_uncitable_evidence_is_not_sent_to_the_model(self):
        retrieval = self.generated_retrieval([{"text": "조건 없음", "metadata": {"section": "global_graduation_conditions"}}])
        with patch("rag.call_ollama", side_effect=AssertionError("No citable source")):
            result = build_answer("학사 규정을 설명해줘", retrieval, self.formatter)
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["status"], "no_evidence")

    def test_context_budget_never_truncates_eligibility_or_exceptions(self):
        evidence = self.evidence("조건: " + "대상자만 " * 100 + "예외: 해당되지 않으면 적용 불가")
        retrieval = self.generated_retrieval([evidence])
        self.assertEqual(_evidence_candidates(retrieval, self.formatter, max_chars=100), [])
        candidates = _evidence_candidates(retrieval, self.formatter)
        self.assertEqual(candidates[0]["text"], evidence["text"])

    def test_thesis_plan_deadline_is_not_replaced_with_submission_eligibility(self):
        with patch("rag.call_ollama", return_value='{"evidence_ids":["E1"]}'):
            result = self.answer("졸업논문 계획서는 언제 제출해?", structured_only=True)
        self.assertIn("졸업예정 학기의 전 학기 초", result["answer"])
        self.assertNotIn("등록횟수 등 결격사유", result["answer"])

    def test_thesis_length_keeps_report_exception(self):
        with patch("rag.call_ollama", return_value='{"evidence_ids":["E1"]}'):
            result = self.answer("졸업논문 분량은 몇 매 이상이야?", structured_only=True)
        self.assertIn("200자 원고지 50매 이상", result["answer"])
        self.assertIn("실험·실습보고서는 분량 제한 없음", result["answer"])


if __name__ == "__main__":
    unittest.main()
