"""고정한 질문을 실제 파이썬 웹 요청으로 평가하고 실패도 그대로 보존한다.

정답 기준은 저장소의 원본 자료이며 제품 답변·검색·임베딩·모델 응답을 모의 처리하지 않는다.
저장된 응답을 재채점할 때도 원래 질문과 자료의 해시가 같은지 확인한다.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def normalized(text: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text).casefold()).replace("*", "").replace("`", "")


def classify_behavior(answer: str) -> str:
    text = normalized(answer)
    clarification = (
        r"정확한졸업요건을확인하려면추가정보", r"질문에적힌조건과별도로",
        r"조건에맞는.{0,60}여러건", r"적용학번범위에해당하는.{0,50}여러건",
        r"졸업방식자료가여러건", r"요청한학과와학기에해당하는.{0,50}여러건",
        r"해당연계전공의이수학점자료가여러건",
    )
    abstention = (
        r"요청하신조건에해당하는근거", r"요청한학번또는학번범위", r"요청하신내용을뒷받침하는근거",
        r"제공된자료에서확인되지", r"개인별수강이력", r"요청한학과·학번의전공필수과목전체목록을확보한상태가아닙니다",
        r"\d{4}학년도전공인정자료는확보되어있지", r"요청한학년도전공인정자료는확보되어있지",
        r".{0,30}졸업시험공지는확보된자료에서확인되지", r"조기졸업에관한요청조건은제공된자료에서확인되지",
    )
    if any(re.match(pattern, text) for pattern in clarification):
        return "clarify"
    if any(re.match(pattern, text) for pattern in abstention):
        return "abstain"
    return "answer" if text else "empty"


def normalized_pattern(pattern: str) -> str:
    # 원문에서 인용한 과목명 등의 공백도 답변과 동일한 기준으로 비교한다.
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", pattern).casefold().replace("\\ ", ""))


@lru_cache(maxsize=1)
def recorded_source_aliases() -> dict[str, set[str]]:
    """같은 출처 식별자에 연결되어 원본에 기록된 주소만 별칭으로 인정한다."""
    raw = json.loads((ROOT / "data/raw/graduation_requirements_2021_2025.json").read_text())
    registry = {record["source_id"]: record for record in raw["sources"]}
    aliases = defaultdict(set)
    for record in registry.values():
        if record.get("url"):
            aliases[record["title"]].add(record["url"])

    def visit(value):
        if isinstance(value, dict):
            sid = value.get("source_id")
            if isinstance(sid, str) and sid in registry and value.get("source_url"):
                aliases[registry[sid]["title"]].add(value["source_url"])
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(raw)
    return dict(aliases)


def source_matches(actual: dict, expected: dict) -> bool:
    accepted_urls = {expected.get("url")} | recorded_source_aliases().get(expected["title"], set())
    return (actual.get("title") == expected["title"] and actual.get("page") == expected["page"]
            and actual.get("url") in accepted_urls)


def evaluate_case(case: dict, http_status: int, response: dict) -> dict:
    schema_ok = (isinstance(response, dict) and set(response) == {"answer", "sources"}
                 and isinstance(response.get("answer"), str) and isinstance(response.get("sources"), list)
                 and all(isinstance(s, dict) and set(s) == {"title", "page", "url"} for s in response.get("sources", [])))
    answer = response.get("answer", "") if schema_ok else ""
    sources = response.get("sources", []) if schema_ok else []
    text = normalized(answer)
    missing = [pattern for pattern in case["required_patterns"] if not re.search(normalized_pattern(pattern), text)]
    forbidden = [pattern for pattern in case["forbidden_patterns"] if re.search(normalized_pattern(pattern), text)]
    behavior = classify_behavior(answer)
    expected_sources = case["expected_sources"]
    missing_sources = [s for s in expected_sources if not any(source_matches(a, s) for a in sources)]
    unexpected_sources = [s for s in sources if not any(source_matches(s, e) for e in expected_sources)]
    behavior_ok = behavior in case["expected_behaviors"]
    flags = {"http_passed": http_status == 200, "schema_passed": schema_ok,
             "behavior_passed": behavior_ok, "content_passed": not missing and not forbidden,
             "sources_passed": not missing_sources and not unexpected_sources}
    return {**flags, "passed": all(flags.values()), "actual_behavior": behavior,
            "response_kind": "excerpt" if normalized(answer).startswith("자료에서확인되는원문근거") else behavior,
            "missing_patterns": missing, "forbidden_patterns": forbidden,
            "missing_sources": missing_sources, "unexpected_sources": unexpected_sources,
            "over_refusal": case["expected_behaviors"] == ["answer"] and behavior in {"abstain", "clarify"},
            "unsupported_answer_risk": "answer" not in case["expected_behaviors"] and behavior == "answer"}


def request_json(url: str, body: dict | None = None, timeout: float = 150) -> tuple[int, dict, float]:
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.load(response), time.perf_counter() - started
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc), time.perf_counter() - started


def file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def latency_summary(values: list[float]) -> dict:
    if not values:
        return {"count": 0}
    values = sorted(values)
    return {"count": len(values), "median_seconds": round(statistics.median(values), 4),
            "p95_seconds": round(values[max(0, math.ceil(len(values) * 0.95) - 1)], 4),
            "max_seconds": round(values[-1], 4)}


def summarize(records: list[dict]) -> dict:
    by_category = defaultdict(list)
    for record in records:
        by_category[record["category"]].append(record)
    successful_transport = [r for r in records if r.get("http_status") == 200]
    expected_answers = [r for r in records if r["expected_behaviors"] == ["answer"]]
    expected_nonanswers = [r for r in records if "answer" not in r["expected_behaviors"]]
    return {
        "passed": sum(r["passed"] for r in records), "total": len(records),
        "pass_rate": round(sum(r["passed"] for r in records) / len(records), 4) if records else None,
        "by_category": {key: {"label": group[0]["category_label"], "passed": sum(r["passed"] for r in group),
                               "total": len(group)} for key, group in by_category.items()},
        "answerable": {"total": len(expected_answers), "passed": sum(r["passed"] for r in expected_answers),
                       "over_refusals": sum(r.get("over_refusal", False) for r in expected_answers)},
        "expected_abstention_or_clarification": {"total": len(expected_nonanswers),
                      "passed": sum(r["passed"] for r in expected_nonanswers),
                      "unsupported_answer_risks": sum(r.get("unsupported_answer_risk", False) for r in expected_nonanswers)},
        "http_statuses": dict(Counter(str(r.get("http_status", "error")) for r in records)),
        "schema_passed": sum(r.get("schema_passed", False) for r in records),
        "content_passed": sum(r.get("content_passed", False) for r in records),
        "sources_passed": sum(r.get("sources_passed", False) for r in records),
        "first_request_seconds": records[0].get("latency_seconds") if records else None,
        "warm_latency": latency_summary([r["latency_seconds"] for r in successful_transport if r["id"] != records[0]["id"]]),
        "excerpt_latency": latency_summary([r["latency_seconds"] for r in successful_transport if r.get("response_kind") == "excerpt"]),
        "failed_ids": [r["id"] for r in records if not r["passed"]],
    }


def wait_for_api(process: subprocess.Popen, url: str) -> None:
    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError("임시 서버가 종료되었습니다. .runtime/logs/diverse_evaluation_*.log 기록을 확인하세요.")
        try:
            request_json(url, timeout=1)
            return
        except (OSError, ValueError):
            time.sleep(0.25)
    raise TimeoutError("임시 서버 시작 시간이 초과되었습니다.")


def stop(process: subprocess.Popen | None) -> None:
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def write_report_files(report: dict, report_path: Path) -> None:
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    with report_path.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["문항번호", "분류", "질문", "통과", "실제응답방식", "응답방식통과", "내용통과", "출처통과", "응답시간초", "답변", "실패내역"])
        writer.writeheader()
        for record in report["cases"]:
            behavior_labels = {"answer": "답변", "clarify": "추가정보요청", "abstain": "답변보류", "empty": "빈답변"}
            writer.writerow({"문항번호": record["id"], "분류": record["category_label"], "질문": record["request"]["question"],
                             "통과": "통과" if record["passed"] else "실패", "실제응답방식": behavior_labels.get(record.get("actual_behavior"), "오류"),
                             "응답방식통과": "통과" if record.get("behavior_passed") else "실패",
                             "내용통과": "통과" if record.get("content_passed") else "실패",
                             "출처통과": "통과" if record.get("sources_passed") else "실패", "응답시간초": record["latency_seconds"],
                             "답변": record.get("response", {}).get("answer", ""),
                             "실패내역": json.dumps({"누락표현": record.get("missing_patterns"), "금지표현": record.get("forbidden_patterns"),
                                                          "누락출처": record.get("missing_sources"), "추가출처": record.get("unexpected_sources"),
                                                          "오류": record.get("error")}, ensure_ascii=False)})


def print_summary(report: dict, path: Path) -> None:
    summary = report["summary"]
    print(f"종합 통과: {summary['passed']}/{summary['total']}", flush=True)
    for group in summary["by_category"].values():
        print(f"{group['label']}: {group['passed']}/{group['total']}", flush=True)
    print(f"평가 기록: {path}\n문항별 표: {path.with_suffix('.csv')}", flush=True)


def rescore_saved_responses(original_path: Path, cases: list[dict], report_path: Path) -> int:
    report = json.loads(original_path.read_text())
    for name, expected_hash in report["source_hashes_before"].items():
        path = Path(name)
        path = path if path.is_absolute() else ROOT / path
        if file_hash(path) != expected_hash:
            raise ValueError(f"원래 실행 당시의 평가 자료 또는 제품 코드가 변경되었습니다: {name}")
    by_id = {case["id"]: case for case in cases}
    if set(by_id) != {record["id"] for record in report["cases"]}:
        raise ValueError("저장된 응답과 평가 문항이 일치하지 않습니다.")
    changed_ids = []
    original_passed = report["summary"]["passed"]
    for record in report["cases"]:
        if record.get("error"):
            continue
        old_pass = record["passed"]
        record.update(evaluate_case(by_id[record["id"]], record["http_status"], record["response"]))
        if record["passed"] != old_pass:
            changed_ids.append(record["id"])
    for record in report["repeatability"]:
        record.update(evaluate_case(by_id[record["id"]], record["http_status"], record["response"]))
    report["summary"] = summarize(report["cases"])
    report["grading_revision"] = {
        "version": 2, "graded_at_utc": datetime.now(timezone.utc).isoformat(),
        "grader_sha256": file_hash(Path(__file__)), "original_report": str(original_path),
        "original_passed": original_passed, "changed_ids": changed_ids,
        "model_responses_reused_without_rerun": True,
        "corrections": ["공백을 제거한 답변과 공백이 남은 원문 인용 표현을 비교하던 채점 오류를 수정했습니다.",
                        "동일한 출처 식별자에 연결되어 원본에 실제 기록된 공식 주소의 별칭을 인정했습니다.",
                        "질문·원본 자료·제품 코드·실제 응답·측정 시간은 변경하지 않았습니다."],
    }
    write_report_files(report, report_path)
    print_summary(report, report_path)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=ROOT / "data/tests/diverse_question_benchmark.jsonl")
    parser.add_argument("--report", type=Path, default=ROOT / "data/tests/diverse_question_evaluation.json")
    parser.add_argument("--port", type=int, default=18010)
    parser.add_argument("--start-ollama", action="store_true", help="실행 중인 로컬 모델 서버가 없을 때만 프로젝트 서버 시작")
    parser.add_argument("--rescore", type=Path, help="서버를 실행하지 않고 저장된 응답을 재채점")
    args = parser.parse_args()
    cases = [json.loads(line) for line in args.cases.read_text().splitlines() if line.strip()]
    if not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("평가 문항은 하나 이상이어야 하며 문항 번호는 중복될 수 없습니다.")
    for case in cases:
        for pattern in case["required_patterns"] + case["forbidden_patterns"]:
            re.compile(pattern)
    if args.rescore:
        return rescore_saved_responses(args.rescore, cases, args.report)
    paths = [args.cases, ROOT / "data/raw/graduation_requirements_2021_2025.json", ROOT / "api.py",
             *[ROOT / "src" / name for name in ("rag.py", "retriever.py", "query_parser.py", "source_formatter.py")]]
    hashes_before = {str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path): file_hash(path) for path in paths}
    env = {**os.environ, "RAG_USE_VECTOR": "true", "HF_HOME": str(ROOT / ".cache/huggingface"), "HF_HUB_OFFLINE": "1",
           "OMP_NUM_THREADS": "2", "TOKENIZERS_PARALLELISM": "false"}
    ollama_base = env.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    base_url = f"http://127.0.0.1:{args.port}"
    logs = ROOT / ".runtime/logs"
    logs.mkdir(parents=True, exist_ok=True)
    api_process = ollama_process = None
    records, repeatability, concurrency = [], [], []
    error = None
    started = time.perf_counter()
    health = None

    def checkpoint() -> dict:
        report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "mocked_external_dependencies": False,
                  "endpoint": base_url + "/chat", "health": health,
                  "dataset_sha256": file_hash(args.cases), "source_hashes_before": hashes_before,
                  "git_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
                  "working_tree_dirty": bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout),
                  "environment": {"python": platform.python_version(), "platform": platform.platform(),
                                  "cpu_threads_configured": 2, "model": env.get("OLLAMA_MODEL", "qwen3:0.6b"),
                                  "packages": {name: importlib.metadata.version(name) for name in ("fastapi", "chromadb", "sentence-transformers", "torch")}},
                  "elapsed_seconds": round(time.perf_counter() - started, 4), "error": error,
                  "summary": summarize(records), "cases": records, "repeatability": repeatability,
                  "concurrency": concurrency,
                  "limitations": ["원본 JSON을 기준으로 작성한 100문항이며 무작위 표본의 전체 정확도가 아닙니다.",
                                   "필수/금지 표현, 조건, 답변 보류, 출처의 자동 채점입니다. 의미 정확성은 실패 사례와 표본 내용 검토로 보완합니다.",
                                   "Python HTTP API까지 측정하며 Spring·프론트·운영 부하는 포함하지 않습니다.",
                                   "첫 요청은 임베딩의 지연 로딩을 포함하며 모든 모델의 완전한 초기 실행 성능을 뜻하지 않습니다."]}
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        return report

    with (logs / "diverse_evaluation_api.log").open("w") as api_log, (logs / "diverse_evaluation_ollama.log").open("w") as ollama_log:
        try:
            try:
                request_json(ollama_base + "/api/tags", timeout=2)
            except OSError:
                if not args.start_ollama:
                    raise RuntimeError("로컬 모델 서버를 먼저 시작하거나 --start-ollama 옵션을 지정하세요.")
                parsed_url = urllib.parse.urlparse(ollama_base)
                if parsed_url.hostname not in {"127.0.0.1", "localhost"}:
                    raise RuntimeError("원격 모델 서버는 자동으로 시작할 수 없습니다.")
                ollama_env = {**env, "OLLAMA_HOST": parsed_url.netloc}
                ollama_process = subprocess.Popen(["bash", "scripts/start_ollama.sh"], cwd=ROOT, env=ollama_env,
                                                 stdout=ollama_log, stderr=subprocess.STDOUT)
                wait_for_api(ollama_process, ollama_base + "/api/tags")
            api_process = subprocess.Popen([sys.executable, "-m", "uvicorn", "api:app", "--host", "127.0.0.1", "--port", str(args.port)],
                                           cwd=ROOT, env=env, stdout=api_log, stderr=subprocess.STDOUT)
            wait_for_api(api_process, base_url + "/openapi.json")
            status, health, _ = request_json(base_url + "/health", timeout=10)
            if status != 200:
                raise RuntimeError(f"실제 벡터 검색 또는 모델 서버가 준비되지 않았습니다: {health}")
            for case in cases:
                case_started = time.perf_counter()
                try:
                    status, response, elapsed = request_json(base_url + "/chat", case["request"])
                    record = {"id": case["id"], "category": case["category"], "category_label": case["category_label"],
                              "request": case["request"], "expected_behaviors": case["expected_behaviors"],
                              "http_status": status, "latency_seconds": round(elapsed, 4), "response": response,
                              **evaluate_case(case, status, response), "error": None}
                except Exception as exc:
                    record = {"id": case["id"], "category": case["category"], "category_label": case["category_label"],
                              "request": case["request"], "expected_behaviors": case["expected_behaviors"],
                              "passed": False, "latency_seconds": round(time.perf_counter() - case_started, 4),
                              "error": f"{type(exc).__name__}: {exc}"}
                records.append(record)
                checkpoint()
                reasons = [name for name in ("behavior", "content", "sources") if not record.get(name + "_passed")]
                reason_labels = {"behavior": "응답방식", "content": "내용", "sources": "출처"}
                print(f"{'통과' if record['passed'] else '실패'} {case['id']} {record['latency_seconds']:.3f}초 {','.join(reason_labels[r] for r in reasons)} | {case['request']['question']}", flush=True)
            # 실패 문항도 같은 질문을 반복하여 실행한다. 결과를 본 뒤 쉬운 문항으로 바꾸지 않는다.
            for case in [c for c in cases if c["id"] in {"06-01", "06-02", "06-04"}]:
                initial = next(r for r in records if r["id"] == case["id"])
                for repetition in (2, 3):
                    status, response, elapsed = request_json(base_url + "/chat", case["request"])
                    repeatability.append({"id": case["id"], "run": repetition, "http_status": status,
                                          "latency_seconds": round(elapsed, 4), "response": response,
                                          "identical_to_first": response == initial.get("response"),
                                          **evaluate_case(case, status, response)})
            concurrent_case = next(c for c in cases if c["id"] == "01-04")
            for workers in (2, 4):
                batch_started = time.perf_counter()
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    replies = list(pool.map(lambda _: request_json(base_url + "/chat", concurrent_case["request"]), range(workers)))
                concurrency.append({"workers": workers, "batch_seconds": round(time.perf_counter() - batch_started, 4),
                                    "passed": all(evaluate_case(concurrent_case, s, b)["passed"] for s, b, _ in replies),
                                    "latencies_seconds": [round(elapsed, 4) for _, _, elapsed in replies]})
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            print(error, flush=True)
        finally:
            stop(api_process)
            stop(ollama_process)
    report = checkpoint()
    report["source_hashes_after"] = {str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path): file_hash(path) for path in paths}
    report["source_unchanged_during_run"] = report["source_hashes_after"] == hashes_before
    write_report_files(report, args.report)
    print_summary(report, args.report)
    return 0 if error is None and len(records) == len(cases) and report["source_unchanged_during_run"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
