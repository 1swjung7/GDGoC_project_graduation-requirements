"""Deterministic regression test for all 23 Week-3 golden questions.

This validates the structured-data answer path and source formatter offline.
It intentionally does not benchmark ChromaDB similarity ranking or invoke Ollama.
Run from project root:
  .venv\\Scripts\\python.exe src\\test_final_regression.py
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rag import build_answer  # noqa: E402
from retriever import GraduationRetriever  # noqa: E402
from source_formatter import SourceFormatter  # noqa: E402

EXPECTED_STATUS = {
    "Q020": "source_not_found",
    "Q021": "coverage_limited",
    "Q022": "scope_not_covered",
}
REQUIRED_ANSWER_TEXT = {
    "Q001": ["33학점", "48학점", "130학점", "단과대학 단위"],
    "Q002": ["130학점", "2021학번~2022학번 공통 표"],
    "Q003": ["33학점", "130학점"],
    "Q004": ["36학점", "48학점", "130학점"],
    "Q005": ["21학점", "42학점"],
    "Q006": ["33학점", "48학점", "130학점"],
    "Q007": ["130학점", "원본 자료에서 확인되지 않습니다", "전공 총학점"],
    "Q008": ["12~15학점", "SW문해 3학점 이상"],
    "Q009": ["15학점", "4개 영역"],
    "Q010": ["파이썬 프로그래밍", "기초통계학", "미적분과 벡터해석 기초", "9학점"],
    "Q011": ["일반화학Ⅰ", "일반화학Ⅱ", "6학점", "9학점", "미확정"],
    "Q012": ["아니요", "총학점만", "영역별 부족"],
    "Q013": ["8학기", "2.0"],
    "Q014": ["D-", "1.0"],
    "Q015": ["같은 의미가 아닙니다", "전공 1·2영역", "별도로 필수로 지정"],
    "Q016": ["AZ001500", "인문 고전의 이해", "인문과학대학 국어국문학과", "입학학번은 별도"],
    "Q017": ["AA000100", "응용국어학의 이해", "인문과학대학 국어국문학과"],
    "Q018": ["졸업시험", "2009학번 이후"],
    "Q019": ["총점 60% 이상", "각각 40% 이상", "4회"],
    "Q020": ["확인되지 않습니다", "대신 적용하지 않았습니다"],
    "Q021": ["전체 목록을 확보한 상태가 아닙니다", "핵심전공", "추가 확인"],
    "Q022": ["2023학년도", "2026학년도 1학기와 2학기", "확보되어 있지 않습니다"],
    "Q023": ["42이상", "21이상"],
}


def source_matches(expected: list[dict[str, Any]], actual: list[dict[str, Any]]) -> bool:
    if not expected:
        return True
    for exp in expected:
        found = False
        for got in actual:
            source_id_ok = not exp.get("source_id") or got.get("source_id") == exp.get("source_id")
            title_ok = not exp.get("document") or got.get("title") == exp.get("document")
            page_ok = True
            if exp.get("page") is not None:
                pages = got.get("page")
                pages = pages if isinstance(pages, list) else [pages]
                page_ok = exp["page"] in pages
            if source_id_ok and title_ok and page_ok:
                found = True
                break
        if not found:
            return False
    return True


def main() -> int:
    test_path = ROOT / "data" / "tests" / "golden_questions.jsonl"
    if not test_path.exists():
        raise FileNotFoundError(f"테스트 데이터셋을 찾을 수 없습니다: {test_path}")
    tests = [json.loads(line) for line in test_path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    retriever = GraduationRetriever(ROOT)
    formatter = SourceFormatter(ROOT)

    passed = 0
    errors: list[str] = []
    details: list[dict[str, Any]] = []
    for case in tests:
        test_id = case["test_id"]
        query = case["question"]
        retrieval = retriever.retrieve(query, structured_only=True)
        result = build_answer(query, retrieval, formatter)
        checks: list[tuple[str, bool]] = []

        actual_filters = (retrieval.get("parsed") or {}).get("filters") or {}
        expected_filters = case.get("expected_filters") or {}
        checks.append(("filters", all(actual_filters.get(k) == v for k, v in expected_filters.items())))

        expected_status = EXPECTED_STATUS.get(test_id, "ok")
        checks.append(("status", retrieval.get("status") == expected_status))

        answer = result.get("answer", "")
        required = REQUIRED_ANSWER_TEXT.get(test_id, [])
        checks.append(("answer", all(term in answer for term in required)))

        expected_sources = case.get("expected_sources") or []
        checks.append(("source", source_matches(expected_sources, result.get("sources") or [])))

        # Ensure records remain scoped for known noisy-query cases.
        if test_id == "Q012":
            checks.append(("scoped_policy_records", len(retrieval.get("structured_matches") or []) <= 2))
        elif test_id == "Q015":
            checks.append(("scoped_definition_records", len(retrieval.get("structured_matches") or []) == 2))
        elif test_id == "Q021":
            checks.append(("coverage_only", len(retrieval.get("structured_matches") or []) == 1))

        failed = [name for name, ok in checks if not ok]
        details.append({
            "test_id": test_id,
            "question": query,
            "status": retrieval.get("status"),
            "structured_match_count": len(retrieval.get("structured_matches") or []),
            "source_count": len(result.get("sources") or []),
            "checks": {name: ok for name, ok in checks},
            "passed": not failed,
            "failed_checks": failed,
        })
        if failed:
            errors.append(f"{test_id}: {', '.join(failed)}")
            print(f"FAIL | {test_id} | {', '.join(failed)}")
        else:
            passed += 1
            print(f"PASS | {test_id}")

    report_path = ROOT / "data" / "tests" / "final_regression_report.json"
    report_path.write_text(json.dumps({
        "test_type": "structured_rag_offline_regression",
        "total": len(tests),
        "passed": passed,
        "failed": len(tests) - passed,
        "pass_rate": round(passed / len(tests), 4) if tests else 0,
        "details": details,
        "limitations": [
            "ChromaDB similarity ranking is not evaluated by this offline test.",
            "Ollama free-form generation quality is not benchmarked; deterministic structured answers are verified."
        ]
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"평가 요약 저장: {report_path.relative_to(ROOT)}")

    print(f"\n최종 구조화 RAG 회귀 테스트: {passed}/{len(tests)} 통과")
    print("검증 범위: 조건 추출 + 구조화 조회 + 정형 답변 + 출처 연결")
    print("참고: 이 테스트는 사용자의 로컬 ChromaDB 벡터 순위와 Ollama의 비정형 생성 품질을 측정하지 않습니다.")
    if errors:
        print("\n실패 항목:\n" + "\n".join(errors))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
