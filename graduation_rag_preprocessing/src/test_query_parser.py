"""Basic parser regression tests against the supplied golden question set.

Run from project root:
  .venv\\Scripts\\python.exe src\\test_query_parser.py
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from query_parser import QueryParser  # noqa: E402


def main() -> int:
    parser = QueryParser(PROJECT_ROOT)
    path = PROJECT_ROOT / "data" / "tests" / "golden_questions.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"테스트셋을 찾을 수 없습니다: {path}")

    total = 0
    passed = 0
    mismatches = []
    with path.open("r", encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                continue
            case = json.loads(line)
            total += 1
            parsed = parser.parse(case["question"])
            actual = parsed["filters"]
            expected = case.get("expected_filters") or {}

            fields_to_check = list(expected)
            missing = []
            wrong = []
            for key in fields_to_check:
                if key not in actual:
                    missing.append(key)
                elif actual[key] != expected[key]:
                    wrong.append((key, expected[key], actual[key]))
            behavior = case.get("expected_behavior")
            if behavior == "clarify_admission_year" and "admission_year" not in parsed["missing_required"]:
                wrong.append(("missing_required", "admission_year", parsed["missing_required"]))
            if not missing and not wrong:
                passed += 1
            else:
                mismatches.append({"test_id": case["test_id"], "missing": missing, "wrong": wrong, "actual": actual})

    print(f"파서 테스트: {passed}/{total}개 기대 조건 일치")
    if mismatches:
        print("\n불일치 항목:")
        for item in mismatches:
            print(json.dumps(item, ensure_ascii=False))
    print("\n주의: 이 테스트는 질문 조건 추출만 검증하며 실제 검색/답변 정확도를 평가하지 않습니다.")
    return 0 if passed == total else 2


if __name__ == "__main__":
    raise SystemExit(main())
