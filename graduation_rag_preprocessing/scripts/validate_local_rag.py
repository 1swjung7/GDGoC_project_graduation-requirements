"""Run real HTTP -> Chroma -> Ollama checks and record local timings.

Requires vector_db and a running Ollama with the configured model.
No retrieval or model responses are mocked. The temporary API is stopped on exit.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from test_final_regression import REQUIRED_ANSWER_TEXT


def request_json(url: str, body: dict | None = None, timeout: int = 240):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.load(response), time.perf_counter() - started
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc), time.perf_counter() - started


def evaluate_policy_case(case: dict, response: dict) -> dict:
    """Check conditions, option/value pairs and exact sources, not isolated numbers."""
    answer = re.sub(r"[^\w\n]", "", response.get("answer", ""))
    missing = [pattern for pattern in case["required_patterns"] if not re.search(pattern, answer)]
    forbidden = [pattern for pattern in case.get("forbidden_patterns", []) if re.search(pattern, answer)]
    expected_sources = case["expected_sources"]
    sources = response.get("sources", [])
    sources_ok = bool(sources) and all(source in expected_sources for source in sources) and all(
        source in sources for source in expected_sources)
    return {"passed": not missing and not forbidden and sources_ok,
            "missing_answer_patterns": missing, "forbidden_answer_patterns": forbidden,
            "sources_passed": sources_ok}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18000)
    args = parser.parse_args()
    report_path = ROOT / "data/tests/local_rag_validation.json"
    logs = ROOT / ".runtime/logs"
    logs.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({"RAG_USE_VECTOR": "true", "HF_HOME": str(ROOT / ".cache/huggingface"),
                "TOKENIZERS_PARALLELISM": "false", "OMP_NUM_THREADS": "2"})
    base_url = f"http://127.0.0.1:{args.port}"
    details = []
    checks = []
    timings = {}
    error = None
    ollama_loaded_before_run = None
    try:
        _, running_models, _ = request_json(os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434") + "/api/ps", timeout=5)
        expected_model = os.getenv("OLLAMA_MODEL", "qwen3:0.6b")
        ollama_loaded_before_run = any(item.get("name") == expected_model for item in running_models.get("models", []))
    except (OSError, ValueError):
        pass
    with (logs / "validation_api.log").open("w") as log:
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "api:app", "--host", "127.0.0.1", "--port", str(args.port)],
            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            for attempt in range(120):
                if process.poll() is not None:
                    raise RuntimeError("검증용 API가 종료되었습니다. .runtime/logs/validation_api.log 확인")
                try:
                    request_json(base_url + "/openapi.json", timeout=1)
                    break
                except (OSError, ValueError):
                    time.sleep(0.25)
            else:
                raise RuntimeError("검증용 API 시작 시간 초과")

            status, health, _ = request_json(base_url + "/health", timeout=10)
            checks.append({"name": "health", "passed": status == 200 and health.get("vector_ready") is True and health.get("ollama_ready") is True, "body": health})
            if not checks[-1]["passed"]:
                raise RuntimeError("실제 벡터 DB와 Ollama가 모두 준비되어야 합니다.")

            golden = [json.loads(line) for line in (ROOT / "data/tests/golden_questions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            for case in golden:
                status, response, elapsed = request_json(base_url + "/chat", {"question": case["question"]})
                answer = response.get("answer", "")
                required = REQUIRED_ANSWER_TEXT.get(case["test_id"], [])
                missing = [term for term in required if term not in answer]
                sources = response.get("sources", [])
                source_ok = all(any(source.get("title") == expected.get("document") and (
                    expected.get("page") is None or source.get("page") == expected["page"]
                ) for source in sources) for expected in case.get("expected_sources", []))
                passed = status == 200 and not missing and source_ok
                details.append({"id": case["test_id"], "question": case["question"], "http_status": status,
                                "latency_seconds": round(elapsed, 4), "passed": passed,
                                "missing_answer_terms": missing, "sources_passed": source_ok, "response": response})
                print(f"{'PASS' if passed else 'FAIL'} {case['test_id']} {elapsed:.2f}s", flush=True)

            policy_cases = [json.loads(line) for line in (ROOT / "data/tests/policy_questions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            for case in policy_cases:
                case_id, question = case["id"], case["question"]
                status, response, elapsed = request_json(base_url + "/chat", {"question": question})
                answer = response.get("answer", "")
                evaluation = evaluate_policy_case(case, response)
                passed = status == 200 and evaluation["passed"]
                details.append({"id": case_id, "question": question, "http_status": status,
                                "latency_seconds": round(elapsed, 4), **evaluation, "passed": passed,
                                "human_review_required": True, "response": response})
                print(f"{'PASS' if passed else 'FAIL'} {case_id} {elapsed:.2f}s | {answer[:140]}", flush=True)

            for name, body, expected_status, answer_token in [
                ("invalid_input", {"question": " "}, 400, None),
                ("condition_conflict", {"question": "2024학번 인문과학대학 졸업학점은?", "year": 2023}, 200, "서로 다릅니다"),
            ]:
                status, response, elapsed = request_json(base_url + "/chat", body)
                passed = status == expected_status and (answer_token is None or answer_token in response.get("answer", ""))
                checks.append({"name": name, "passed": passed, "http_status": status, "response": response})

            body = {"question": "졸업 총학점은?", "year": 2023, "college": "인문과학대학"}
            warm_runs = [request_json(base_url + "/chat", body)[2] for _ in range(3)]
            with ThreadPoolExecutor(max_workers=2) as pool:
                concurrent = list(pool.map(lambda _: request_json(base_url + "/chat", body), range(2)))
            checks.append({"name": "two_concurrent_requests", "passed": all(status == 200 and "130학점" in response.get("answer", "") for status, response, _ in concurrent)})
            timings = {
                "ollama_model_loaded_before_run": ollama_loaded_before_run,
                "first_chat_seconds": details[0]["latency_seconds"],
                "warm_structured_seconds": [round(value, 4) for value in warm_runs],
                "warm_structured_median_seconds": round(statistics.median(warm_runs), 4),
                "two_concurrent_structured_seconds": [round(value, 4) for _, _, value in concurrent],
                "note": "이 PC의 소규모 측정값이며 운영 부하 성능을 보장하지 않습니다. 생성 응답은 별도 사례별 시간을 확인하세요.",
            }
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            print(error, flush=True)
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    passed = error is None and bool(details) and all(item["passed"] for item in checks + details)
    report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "all_checks_passed": passed,
              "mocked_external_dependencies": False, "error": error, "checks": checks, "timings": timings, "cases": details,
              "limitations": ["등록·유예·심폐소생술은 원본 구조화 값으로 직접 답변합니다. 모델의 원문 선택 경로는 validate_answer_grounding.py에서 별도로 검사합니다.",
                              "정책 답변은 조건·등록방식별 값·금지 표현·정확한 출처를 검사하며 포괄적 의미 정확도 평가는 아닙니다. 별도 내용 검토도 필요합니다.",
                              "Spring·프론트·배포 서버와의 통합은 검증하지 않습니다."]}
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Report: {report_path}\nPassed: {passed}", flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
