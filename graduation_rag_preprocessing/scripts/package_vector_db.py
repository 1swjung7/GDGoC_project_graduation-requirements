"""Package an idle vector DB and test extraction in a separate subprocess."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    database = ROOT / "vector_db"
    manifest = json.loads((database / "build_manifest.json").read_text(encoding="utf-8"))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    artifacts = ROOT / "artifacts"
    artifacts.mkdir(exist_ok=True)
    target = artifacts / f"vector_db_{stamp}.zip"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(database.rglob("*")):
            if path.is_file():
                archive.write(path, str(path.relative_to(ROOT)))
        lock = ROOT / "requirements-runtime.lock.txt"
        if lock.exists():
            archive.write(lock, lock.name)
    with zipfile.ZipFile(target) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"압축 파일 검증 실패: {bad}")
        with tempfile.TemporaryDirectory(prefix="vector-restore-", dir=ROOT / ".runtime") as restored:
            archive.extractall(restored)
            code = """
import chromadb, sys
client = chromadb.PersistentClient(path=sys.argv[1])
collection = client.get_collection(sys.argv[2], embedding_function=None)
assert collection.count() == int(sys.argv[3])
record = collection.get(limit=1, include=['embeddings'])
assert len(record['embeddings'][0]) == int(sys.argv[4])
result = collection.query(query_embeddings=[record['embeddings'][0].tolist()], n_results=1, include=['distances'])
assert abs(result['distances'][0][0]) < 1e-4
print('Restored DB count, vector dimension and nearest-neighbor query passed.')
"""
            subprocess.run([sys.executable, "-c", code, str(Path(restored) / "vector_db"), manifest["collection"],
                            str(manifest["chunk_count"]), str(manifest["embedding"]["dimension"])], check=True)
    with target.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    target.with_suffix(".zip.sha256").write_text(f"{digest}  {target.name}\n", encoding="utf-8")
    print(f"Archive: {target}\nSHA256: {digest}\nBytes: {target.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
