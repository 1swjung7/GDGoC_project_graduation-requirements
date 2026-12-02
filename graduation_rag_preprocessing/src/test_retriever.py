"""Structured lookup regression tests for the Week-3 Retriever.

Run from project root:
  .venv\\Scripts\\python.exe src\\test_retriever.py
These tests do not require ChromaDB; they validate deterministic JSON lookups.
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from retriever import GraduationRetriever  # noqa: E402


def find_record(result, record_type):
    return [x.get("record", {}) for x in result["structured_matches"] if x.get("record_type") == record_type]


def main() -> int:
    retriever = GraduationRetriever(ROOT)
    tests = []

    # Cohort + college exact graduation credit lookup.
    r = retriever.retrieve("2023학번 인문과학대학의 교양, 전공, 졸업 총학점은 각각 얼마야?", structured_only=True)
    rows = find_record(r, "graduation_requirements_by_admission_year")
    ok = any((x.get("requirements_numeric") or {}).get("general_total") == 33 and
             (x.get("requirements_numeric") or {}).get("major_total") == 48 and
             (x.get("requirements_numeric") or {}).get("total_graduation") == 130 for x in rows)
    tests.append(("cohort_college_exact", ok, r["status"]))

    # Program-specific credit row.
    r = retriever.retrieve("2024학번 AI융합학부의 부전공과 복수전공 최소 학점은?", structured_only=True)
    rows = find_record(r, "graduation_requirements_by_admission_year")
    ok = any((x.get("requirements_numeric") or {}).get("minor") == 21 and
             (x.get("requirements_numeric") or {}).get("double_major_total") == 42 for x in rows)
    tests.append(("program_credit", ok, r["status"]))

    # Keep null as null; never infer major_total from major_core.
    r = retriever.retrieve("2025학번 바이오헬스융합학부의 졸업 총학점과 전공 총학점은?", structured_only=True)
    rows = find_record(r, "graduation_requirements_by_admission_year")
    ok = any((x.get("requirements_numeric") or {}).get("total_graduation") == 130 and
             (x.get("requirements_numeric") or {}).get("major_total") is None for x in rows)
    tests.append(("null_not_inferred", ok, r["status"]))

    # Core-major and individually mandatory courses are not equivalent.
    r = retriever.retrieve("핵심전공 과목은 모두 전공필수 과목이야?", structured_only=True)
    rows = find_record(r, "major_completion_classification_rules")
    ok = any(x.get("term") == "핵심전공" for x in rows) and any(x.get("term") == "전공필수" for x in rows)
    tests.append(("major_core_not_same_as_mandatory", ok, r["status"]))

    # Course recognition: offering year and semester are distinct from admission year.
    r = retriever.retrieve("2026학년도 1학기 AZ001500 인문 고전의 이해는 인문융합예술대학 국어국문학과에서 전공인정돼?", structured_only=True)
    rows = find_record(r, "major_recognition_courses")
    ok = any(x.get("course_code") == "AZ001500" and x.get("semester") == "1학기" and
             x.get("recognized_department") == "인문융합예술대학 국어국문학과" for x in rows)
    tests.append(("recognition_exact", ok, r["status"]))

    # 2023 offering-year recognition data is outside coverage; do not return 2026 rows as answers.
    r = retriever.retrieve("2023학년도 전공인정 과목 목록을 학과별로 보여줘.", structured_only=True)
    rows = find_record(r, "major_recognition_courses")
    coverage = find_record(r, "major_recognition_coverage")
    ok = len(rows) == 0 and bool(coverage) and r["status"] == "scope_not_covered"
    tests.append(("historical_recognition_out_of_scope", ok, r["status"]))

    # Graduation exam not-found entry is explicitly preserved.
    r = retriever.retrieve("식품영양학과 2023학년도 졸업시험의 과목별 합격 점수는?", structured_only=True)
    rows = find_record(r, "department_graduation_exam_rules")
    ok = any(x.get("status") == "not_found" for x in rows) and r["status"] == "source_not_found"
    tests.append(("exam_not_found_stays_not_found", ok, r["status"]))

    # Coverage limitation for major-required full list.
    r = retriever.retrieve("2023학번 AI융합학부 전공필수 과목 전체 목록을 알려줘.", structured_only=True)
    rows = find_record(r, "major_required_course_coverage_by_cohort")
    ok = bool(rows) and r["status"] == "coverage_limited"
    tests.append(("major_required_coverage_caveat", ok, r["status"]))

    passed = sum(1 for _, ok, _ in tests if ok)
    for name, ok, status in tests:
        print(f"{'PASS' if ok else 'FAIL'} | {name} | status={status}")
    print(f"\nRetriever 구조화 조회 테스트: {passed}/{len(tests)} 통과")
    return 0 if passed == len(tests) else 2


if __name__ == "__main__":
    raise SystemExit(main())
