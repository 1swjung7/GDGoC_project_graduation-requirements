"""Build a local ChromaDB index from the prepared RAG chunks.

Run from the project root:
    python src/build_vector_db.py --reset
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHUNKS_PATH = PROJECT_ROOT / "data" / "processed" / "rag_chunks.jsonl"
DB_PATH = PROJECT_ROOT / "vector_db"
COLLECTION_NAME = "sungshin_graduation_requirements"
MODEL_NAME = "intfloat/multilingual-e5-small"


def load_chunks(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(
            f"청크 파일을 찾을 수 없습니다: {path}\n"
            "프로젝트 루트에서 실행 중인지, data/processed/rag_chunks.jsonl이 있는지 확인하세요."
        )

    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSONL {line_no}번째 줄을 읽을 수 없습니다: {exc}") from exc

            chunk_id = row.get("id")
            text = row.get("text")
            if not chunk_id or not isinstance(text, str) or not text.strip():
                print(f"경고: {line_no}번째 줄은 id 또는 text가 없어 제외합니다.")
                continue
            rows.append(row)

    ids = [str(row["id"]) for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("rag_chunks.jsonl에 중복 id가 있습니다. 먼저 전처리 결과를 확인하세요.")
    if not rows:
        raise ValueError("벡터화할 청크가 없습니다.")
    return rows


def chroma_metadata(row: dict[str, Any]) -> dict[str, Any]:
    """Convert metadata to Chroma-supported scalar values; omit blanks/nulls."""
    raw = row.get("metadata") or {}
    result: dict[str, Any] = {}
    for key, value in raw.items():
        if value is None or value == "":
            continue
        if isinstance(value, (str, int, float, bool)):
            result[str(key)] = value
        else:
            result[str(key)] = json.dumps(value, ensure_ascii=False, sort_keys=True)
    result["chunk_id"] = str(row["id"])
    if isinstance(row.get("structured_data"), dict):
        # Keep the original structured record in JSONL, not in Chroma metadata.
        result["has_structured_data"] = True
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="rag_chunks.jsonl을 임베딩하여 로컬 ChromaDB를 구축합니다.")
    parser.add_argument("--reset", action="store_true", help="기존 컬렉션을 삭제하고 새로 생성합니다.")
    parser.add_argument("--batch-size", type=int, default=32, help="임베딩 배치 크기 (기본값: 32)")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="임베딩 실행 장치 (기본값: cpu)")
    args = parser.parse_args()

    if args.batch_size < 1:
        parser.error("--batch-size는 1 이상이어야 합니다.")

    try:
        from sentence_transformers import SentenceTransformer
        import chromadb
    except ImportError as exc:
        print("필요한 패키지가 설치되지 않았습니다.")
        print("프로젝트 루트에서 다음 명령을 실행하세요: python -m pip install -r requirements-rag.txt")
        print(f"상세 오류: {exc}")
        return 1

    rows = load_chunks(CHUNKS_PATH)
    texts = [str(row["text"]).strip() for row in rows]
    ids = [str(row["id"]) for row in rows]
    metadatas = [chroma_metadata(row) for row in rows]

    print(f"청크 {len(rows)}개를 불러왔습니다.")
    print(f"임베딩 모델을 불러옵니다: {MODEL_NAME}")
    print("최초 실행 시 모델 파일 다운로드가 필요할 수 있습니다.")
    model = SentenceTransformer(MODEL_NAME, device=args.device)

    # multilingual-e5 모델은 문서와 질문에 각각 passage/query 접두어를 사용합니다.
    passages = [f"passage: {text}" for text in texts]
    embeddings = model.encode(
        passages,
        batch_size=args.batch_size,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )

    DB_PATH.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(DB_PATH))

    if args.reset:
        try:
            client.delete_collection(COLLECTION_NAME)
            print("기존 컬렉션을 삭제했습니다.")
        except Exception:
            # First build: there is no collection to delete.
            pass

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine", "embedding_model": MODEL_NAME},
    )

    for start in range(0, len(rows), args.batch_size):
        end = min(start + args.batch_size, len(rows))
        collection.upsert(
            ids=ids[start:end],
            documents=texts[start:end],
            metadatas=metadatas[start:end],
            embeddings=embeddings[start:end].tolist(),
        )
        print(f"저장 진행: {end}/{len(rows)}")

    print("\n벡터 DB 구축이 완료되었습니다.")
    print(f"저장 위치: {DB_PATH}")
    print(f"컬렉션: {COLLECTION_NAME}")
    print(f"저장된 청크 수: {collection.count()}")
    print(f"임베딩 모델: {MODEL_NAME}")
    print("참고: structured_lookup.jsonl은 정확한 과목·학점 조회용으로 별도 유지합니다.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"오류: {exc}", file=sys.stderr)
        raise
