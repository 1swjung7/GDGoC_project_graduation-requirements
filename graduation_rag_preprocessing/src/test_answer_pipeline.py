"""Offline checks for deterministic answers and source-ID resolution."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag import build_answer  # noqa: E402
from retriever import GraduationRetriever  # noqa: E402
from source_formatter import SourceFormatter  # noqa: E402


def main() -> int:
    retriever = GraduationRetriever(ROOT)
    formatter = SourceFormatter(ROOT)
    cases = [
        (
            "2023학번 인문과학대학 졸업학점 기준을 알려줘",
            ["졸업 총학점: 130학점", "교양 총학점: 33학점", "16페이지"],
        ),
        (
            "AI융합학부 학생이 이수해야 하는 지정 교양과목은?",
            ["파이썬 프로그래밍", "기초통계학", "미적분과 벡터해석 기초", "9학점", "34페이지"],
        ),
        (
            "2026학년도 1학기 AZ001500 인문 고전의 이해는 인문과학대학 국어국문학과에서 전공인정돼?",
            ["인문 고전의 이해", "AZ001500", "인문과학대학 국어국문학과", "개설학과별 전공인정과목 조회(2026년도 1학기)"],
        ),
    ]
    passed = 0
    for name, (query, expected) in enumerate(cases, start=1):
        try:
            retrieval = retriever.retrieve(query, structured_only=True)
            result = build_answer(query, retrieval, formatter)
            joined = result["answer"] + "\n" + result["source_text"]
            missing = [token for token in expected if token not in joined]
            if not missing:
                print(f"PASS | case_{name}")
                passed += 1
            else:
                print(f"FAIL | case_{name} | missing={missing}")
        except Exception as exc:
            print(f"FAIL | case_{name} | error={exc}")
    print(f"\n답변·출처 테스트: {passed}/{len(cases)} 통과")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
