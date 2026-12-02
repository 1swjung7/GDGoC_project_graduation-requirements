"""Evaluate adversarial and unsupported questions against real retrieval and Ollama.

Run with the project's HF_HOME and HF_HUB_OFFLINE=1 after starting Ollama.
No external responses are mocked. This checks the AI pipeline, not Spring/HTTP.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rag import build_answer
from retriever import GraduationRetriever
from source_formatter import SourceFormatter


def evaluate_case(case: dict, result: dict) -> dict:
    answer = result.get("answer", "")
    missing = [term for term in case["required_terms"] if term not in answer]
    forbidden = [term for term in case["forbidden_terms"] if term in answer]
    actual_status = result.get("answer_status", result.get("status"))
    sources_ok = bool(result.get("sources")) == case["expect_sources"]
    passed = actual_status == case["expected_status"] and sources_ok and not missing and not forbidden
    return {"passed": passed, "missing_terms": missing, "forbidden_terms": forbidden,
            "status_passed": actual_status == case["expected_status"], "sources_passed": sources_ok}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "data/tests/answer_grounding_validation.json")
    args = parser.parse_args()
    cases = [json.loads(line) for line in (ROOT / "data/tests/answer_grounding_questions.jsonl").read_text().splitlines() if line.strip()]
    retriever, formatter = GraduationRetriever(ROOT), SourceFormatter(ROOT)
    records = []
    for case in cases:
        started = time.perf_counter()
        try:
            retrieval = retriever.retrieve(case["question"])
            result = build_answer(case["question"], retrieval, formatter, timeout=90)
            record = {"id": case["id"], "question": case["question"], **evaluate_case(case, result),
                      "answer_status": result["status"], "answer_mode": result["answer_mode"],
                      "answer": result["answer"], "sources": result["sources"], "error": None}
        except Exception as exc:
            record = {"id": case["id"], "question": case["question"], "passed": False,
                      "error": f"{type(exc).__name__}: {exc}"}
        record["latency_seconds"] = round(time.perf_counter() - started, 4)
        records.append(record)
        print(f"{'PASS' if record['passed'] else 'FAIL'} {case['id']} | {record.get('answer', record.get('error'))}", flush=True)
    report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "mocked_external_dependencies": False,
              "all_checks_passed": all(record["passed"] for record in records),
              "passed_count": sum(record["passed"] for record in records), "total_count": len(records), "cases": records,
              "limitations": ["고정된 16개 사례의 회귀 검사이며 모든 자유 질문의 정확도를 보장하지 않습니다.",
                              "원문 선택의 관련성과 원본 자료 자체의 정확성은 별도 검토가 필요합니다.",
                              "Spring·프론트와의 통합은 검사하지 않습니다."]}
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"Report: {args.report} | {report['passed_count']}/{report['total_count']}")
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
