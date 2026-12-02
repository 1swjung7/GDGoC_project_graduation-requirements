"""Keep registration questions grounded in their own evidence group."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rag import _relevant_retrieval_for_sources


class AnswerContextTests(unittest.TestCase):
    def test_registration_vector_evidence_is_not_replaced_by_generic_thesis_rule(self):
        evidence = [{"text": "학점등록은 수강신청 필수, 논문·인증등록은 수강신청 불가", "metadata": {"section": "graduation_registration_options"}}]
        retrieval = {"status": "ok", "parsed": {"intent": "general_policy", "query": "학점등록과 논문·인증등록의 수강신청은?"},
                     "structured_matches": [{"record_type": "global_graduation_conditions", "record": {"rule": "졸업논문 방식에 합격해야 함"}}],
                     "vector_evidence": evidence}
        result = _relevant_retrieval_for_sources(retrieval)
        self.assertEqual(result["structured_matches"], [])
        self.assertEqual(result["vector_evidence"], evidence)

    def test_graduation_deferral_uses_registration_evidence(self):
        evidence = [{"text": "유예는 총 4회", "metadata": {"section": "graduation_registration_options"}}]
        retrieval = {"status": "ok", "parsed": {"intent": "general_policy", "query": "학사학위취득 유예는 몇 회 가능해?"},
                     "structured_matches": [], "vector_evidence": evidence}
        self.assertEqual(_relevant_retrieval_for_sources(retrieval)["vector_evidence"], evidence)

    def test_general_graduation_policy_keeps_exact_structured_evidence(self):
        matches = [{"record_type": "required_category_credit_check", "record": {"rule": "영역별 이수 필요"}}]
        retrieval = {"status": "ok", "parsed": {"intent": "general_policy", "query": "총학점만 채우면 졸업해?"},
                     "structured_matches": matches, "vector_evidence": [{"text": "일반 설명"}]}
        result = _relevant_retrieval_for_sources(retrieval)
        self.assertEqual(result["structured_matches"], matches)
        self.assertEqual(result["vector_evidence"], [])


if __name__ == "__main__":
    unittest.main()
