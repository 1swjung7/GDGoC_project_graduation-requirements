#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_dir"
export HF_HOME="${HF_HOME:-$project_dir/.cache/huggingface}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
export TOKENIZERS_PARALLELISM=false
export RAG_USE_VECTOR="${RAG_USE_VECTOR:-true}"
exec "$project_dir/.venv-rag/bin/python" -m uvicorn api:app --host "${API_HOST:-127.0.0.1}" --port "${API_PORT:-8000}"
