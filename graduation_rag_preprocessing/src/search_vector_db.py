"""Search the local ChromaDB index with a Korean natural-language question.

Run from the project root:
    python src/search_vector_db.py --query "2023학번 졸업학점 기준을 알려줘"
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "vector_db"
COLLECTION_NAME = "sungshin_graduation_requirements"
MODEL_NAME = "intfloat/multilingual-e5-small"


def main() -> int:
    parser = argparse.ArgumentParser(description="ChromaDB에 저장된 졸업요건 청크를 검색합니다.")
    parser.add_argument("--query", required=True, help="검색할 질문")
    parser.add_argument("--top-k", type=int, default=5, help="가져올 검색 결과 수 (기본값: 5)")
    parser.add_argument("--year", type=int, choices=[2021, 2022, 2023, 2024, 2025], help="admission_year 메타데이터 필터")
    args = parser.parse_args()

    if args.top_k < 1:
        parser.error("--top-k는 1 이상이어야 합니다.")

    if not DB_PATH.exists():
        print("벡터 DB 폴더를 찾을 수 없습니다. 먼저 python src/build_vector_db.py --reset 을 실행하세요.")
        return 1

    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        print("필요한 패키지가 없습니다. python -m pip install -r requirements-rag.txt")
        print(f"상세 오류: {exc}")
        return 1

    client = chromadb.PersistentClient(path=str(DB_PATH))
    try:
        collection = client.get_collection(COLLECTION_NAME, embedding_function=None)
    except Exception:
        print("ChromaDB 컬렉션이 없습니다. 먼저 python src/build_vector_db.py --reset 을 실행하세요.")
        return 1

    total = collection.count()
    if total == 0:
        print("벡터 DB에 저장된 청크가 없습니다.")
        return 1

    manifest_path = DB_PATH / "build_manifest.json"
    if manifest_path.exists():
        import json
        embedding = json.loads(manifest_path.read_text(encoding="utf-8")).get("embedding", {})
        if embedding.get("model", MODEL_NAME) != MODEL_NAME:
            raise ValueError("벡터 DB 생성 모델과 검색 모델이 다릅니다.")
    else:
        embedding = {}
    model = SentenceTransformer(MODEL_NAME, device="cpu", revision=embedding.get("revision"))
    query_embedding = model.encode(
        [f"query: {args.query}"],
        convert_to_numpy=True,
        normalize_embeddings=True,
    )[0].tolist()

    where = {"admission_year": args.year} if args.year is not None else None
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(args.top_k, total),
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    ids = result.get("ids", [[]])[0]
    docs = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    if not ids:
        print("조건에 맞는 검색 결과가 없습니다. --year 필터를 빼고 다시 검색해 보세요.")
        return 0

    print(f"\n검색 질문: {args.query}")
    print(f"검색 결과: {len(ids)}건\n")
    for index, (chunk_id, doc, metadata, distance) in enumerate(zip(ids, docs, metadatas, distances), start=1):
        metadata = metadata or {}
        print("=" * 80)
        print(f"[{index}] {metadata.get('section_label', metadata.get('section', '자료'))}")
        print(f"ID: {chunk_id} | cosine distance: {distance:.4f}")
        for key in ["admission_year", "colleges", "departments", "programs", "source_titles", "source_pages"]:
            value = metadata.get(key)
            if value not in (None, ""):
                print(f"{key}: {value}")
        print("\n" + (doc or ""))
    print("\n" + "=" * 80)
    print("주의: 검색 결과는 근거 후보입니다. 졸업학점·과목 인정 여부는 구조화 조회 데이터와 원문 출처도 함께 확인해야 합니다.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"오류: {exc}", file=sys.stderr)
        raise
