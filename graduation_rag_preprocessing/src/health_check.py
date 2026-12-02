from __future__ import annotations
import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = [
    ROOT / "data/raw/graduation_requirements_2021_2025.json",
    ROOT / "data/processed/structured_lookup.jsonl",
    ROOT / "data/processed/rag_chunks.jsonl",
    ROOT / "data/tests/golden_questions.jsonl",
    ROOT / "src/query_parser.py",
    ROOT / "src/retriever.py",
    ROOT / "src/rag.py",
    ROOT / "src/source_formatter.py",
    ROOT / "app.py",
]


def main() -> int:
    failed = False
    print("=== 성신여대 졸업요건 챗봇 상태 점검 ===")
    for path in REQUIRED_FILES:
        ok = path.exists()
        print(f"{'[OK]' if ok else '[FAIL]'} {path.relative_to(ROOT)}")
        failed |= not ok

    for module in ["chromadb", "sentence_transformers", "streamlit"]:
        ok = importlib.util.find_spec(module) is not None
        print(f"{'[OK]' if ok else '[MISSING]'} Python package: {module}")
        if module in {"chromadb", "sentence_transformers", "streamlit"}:
            failed |= not ok

    try:
        import chromadb
        client = chromadb.PersistentClient(path=str(ROOT / "vector_db"))
        collection = client.get_collection("sungshin_graduation_requirements")
        count = collection.count()
        print(f"{'[OK]' if count > 0 else '[FAIL]'} ChromaDB collection: {count:,} chunks")
        failed |= count <= 0
    except Exception as exc:
        print(f"[FAIL] ChromaDB collection: {exc}")
        failed = True

    try:
        req = urllib.request.Request("http://localhost:11434/api/tags")
        with urllib.request.urlopen(req, timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        names = [str(x.get("name", "")) for x in payload.get("models", [])]
        qwen = any(x == "qwen3:0.6b" or x.startswith("qwen3:0.6b:") for x in names)
        print(f"{'[OK]' if qwen else '[WARN]'} Ollama Qwen3 0.6B: {'사용 가능' if qwen else '모델 미설치'}")
        if not qwen:
            print("       설치: ollama pull qwen3:0.6b")
    except Exception:
        print("[WARN] Ollama 서버 연결 안 됨 (http://localhost:11434)")
        print("       Ollama 앱을 실행하거나 PowerShell에서 ollama serve 실행")

    if failed:
        print("\n필수 파일·패키지·벡터 DB 중 누락 항목이 있습니다.")
        return 1
    print("\n기본 실행 구성 확인 완료. Ollama 상태가 [WARN]이면 자연어 생성형 답변만 제한됩니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
