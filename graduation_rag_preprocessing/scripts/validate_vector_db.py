"""Check persisted vectors, source metadata and a small real search sample."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HOME", str(ROOT / ".cache/huggingface"))
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.path.insert(0, str(ROOT / "src"))

from retriever import GraduationRetriever
from source_formatter import SourceFormatter


def classify_file_hashes(file_checks: dict[str, bool]) -> dict:
    # Serving-code changes do not alter persisted embeddings. Keep them visible
    # in the report without treating them as changed DB inputs.
    runtime_files = {"api.py", "src/rag.py", "src/retriever.py", "src/query_parser.py", "src/source_formatter.py"}
    build_inputs = {path: passed for path, passed in file_checks.items() if path not in runtime_files}
    required_inputs = {"data/processed/rag_chunks.jsonl", "data/processed/structured_lookup.jsonl",
                       "data/raw/graduation_requirements_2021_2025.json", "src/build_vector_db.py", "src/preprocess.py"}
    return {"build_inputs_unchanged": required_inputs.issubset(build_inputs) and all(build_inputs.values()),
            "all_build_files_unchanged": all(file_checks.values()),
            "runtime_code_changes": [path for path, passed in file_checks.items() if path in runtime_files and not passed]}


def main() -> int:
    import chromadb
    import numpy as np

    manifest = json.loads((ROOT / "vector_db/build_manifest.json").read_text(encoding="utf-8"))
    client = chromadb.PersistentClient(path=str(ROOT / "vector_db"))
    collection = client.get_collection(manifest["collection"], embedding_function=None)
    stored = collection.get(include=["embeddings", "metadatas"])
    chunks = [json.loads(line) for line in (ROOT / "data/processed/rag_chunks.jsonl").read_text(encoding="utf-8").splitlines()]
    vectors = np.asarray(stored["embeddings"])
    checks = {
        "exact_chunk_ids": set(stored["ids"]) == {row["id"] for row in chunks},
        "count_matches_manifest": collection.count() == manifest["chunk_count"],
        "dimension_matches_manifest": vectors.shape == (manifest["chunk_count"], manifest["embedding"]["dimension"]),
        "finite_vectors": bool(np.isfinite(vectors).all()),
        "normalized_vectors": bool(np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-4)),
    }
    data_hashes = {}
    for relative, expected in manifest["file_sha256"].items():
        with (ROOT / relative).open("rb") as stream:
            data_hashes[relative] = hashlib.file_digest(stream, "sha256").hexdigest() == expected
    provenance = classify_file_hashes(data_hashes)
    checks["build_inputs_unchanged"] = provenance["build_inputs_unchanged"]

    formatter = SourceFormatter(ROOT)
    url_checks = []
    for chunk_id, metadata in zip(stored["ids"], stored["metadatas"]):
        urls = {url.strip() for url in metadata.get("source_urls", "").split("|") if url.strip()}
        if urls:
            sources = formatter.collect({"vector_evidence": [{"metadata": metadata}]})
            url_checks.append({"chunk": chunk_id, "passed": urls.issubset({source["url"] for source in sources})})
    checks["every_stored_source_url_preserved"] = bool(url_checks) and all(item["passed"] for item in url_checks)

    retriever = GraduationRetriever(ROOT)
    cases = []
    for question, expected_section in [
        ("학사학위취득 유예는 최대 몇 회까지 가능해?", "graduation_registration_options"),
        ("학점등록과 논문·인증등록의 수강신청 가능 여부는 어떻게 달라?", "graduation_registration_options"),
        ("교직 이수자는 심폐소생술 실습을 몇 회 이수해야 해?", "teacher_qualification_requirements"),
    ]:
        started = time.perf_counter()
        retrieval = retriever.retrieve(question)
        elapsed = time.perf_counter() - started
        evidence = retrieval["vector_evidence"]
        sections = [item.get("metadata", {}).get("section") for item in evidence]
        passed = expected_section in sections
        cases.append({"question": question, "passed": passed, "expected_section": expected_section,
                      "latency_seconds": round(elapsed, 4), "top_k_sections": sections,
                      "evidence": [{"id": item["id"], "distance": item["distance"]} for item in evidence]})
        print(f"{'PASS' if passed else 'FAIL'} {elapsed:.3f}s {question} | {sections}", flush=True)
    checks["three_reference_searches"] = all(item["passed"] for item in cases)
    report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "all_checks_passed": all(checks.values()),
              "checks": checks, "file_hash_checks": data_hashes, "build_provenance": provenance, "shape": list(vectors.shape),
              "source_url_chunk_count": len(url_checks), "source_url_failures": [item for item in url_checks if not item["passed"]],
              "search_cases": cases, "limitations": ["검색 예시 3개를 확인한 결과이며 포괄적 검색 정확도 평가는 아닙니다.",
                  "DB 생성 당시 해시는 변경하지 않습니다. 데이터·전처리·DB 생성 코드 변경은 실패로 처리하고, 조회·답변 코드 변경은 build_provenance에 별도 표시합니다.",
                  "Ollama 생성 답변은 별도 HTTP 검증에서 확인합니다."]}
    output = ROOT / "data/tests/vector_db_validation.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks, ensure_ascii=False), flush=True)
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
