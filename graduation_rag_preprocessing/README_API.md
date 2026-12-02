# 졸업요건 Python AI API

Spring `backend` 브랜치의 `ChatRequest`, `AiServerResponseDto`, `ChatSourceDto`에 맞춘 HTTP API입니다.
기존 `app.py`는 Streamlit UI이며, 새 서버의 진입점은 `api.py`입니다.

전체 RAG용 로컬 환경은 `.venv-rag`, 검색 DB는 `vector_db/`, 모델 캐시는 `.cache/`와 `.runtime/`을 사용합니다.
환경·DB·모델·압축본은 Git 추적 대상에서 제외됩니다. 이번 로컬 작업의 검증 결과와 남은 협의 사항은 `docs/LOCAL_AI_PROGRESS.md`에 기록합니다.

```text
프론트 → Spring POST /api/chat → Python POST /chat → Retriever → 답변 생성
```

## 설치와 실행

프로젝트 폴더에서 실행합니다. 기존 Streamlit 가상환경과 분리하려면 아래처럼 `.venv-api`를 사용합니다.
API 의존성만으로 구조화 데이터 경로를 검증할 수 있습니다. 전체 벡터 검색에는 별도 RAG 패키지·DB·임베딩 모델이 필요합니다.

Linux / WSL:

```bash
python3 -m venv .venv-api
.venv-api/bin/python -m pip install -r requirements-api.txt

# 우선 벡터 DB 없이 구조화 데이터로 API 연결 확인
RAG_USE_VECTOR=false .venv-api/bin/python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Windows PowerShell:

```powershell
py -m venv .venv-api
.\.venv-api\Scripts\python.exe -m pip install -r requirements-api.txt
$env:RAG_USE_VECTOR = "false"
.\.venv-api\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- 상태 확인: `GET http://127.0.0.1:8000/health`
- AI 질의: `POST http://127.0.0.1:8000/chat`

백엔드가 다른 PC에서 실행된다면 접근 가능한 AI 서버 주소를 사용하고, 필요한 경우 Uvicorn의 `--host`를 `0.0.0.0`으로 바꿉니다.
현재 API는 서버 간 호출용이며 인증을 구현하지 않았습니다. 외부 공개 여부와 접근 제어는 배포 전에 정합니다.

## 요청과 응답

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"졸업하려면 총 몇 학점이 필요해?","year":2023,"college":"인문과학대학","department":"국어국문학과"}'
```

요청:

| 필드 | 형식 | 규칙 |
|---|---|---|
| `question` | 문자열 | 필수, 앞뒤 공백 제거 후 1~4,000자 |
| `year` | 정수 또는 null | 선택, 입학년도, 2000~2099 범위. `"2023"` 같은 문자열은 허용하지 않음 |
| `college` | 문자열 또는 null | 선택, 최대 100자. 빈 문자열은 미입력으로 처리 |
| `department` | 문자열 또는 null | 선택, 최대 100자. 빈 문자열은 미입력으로 처리 |

추가 필드는 허용하지 않습니다. 지원 데이터는 2021~2025학번 중심이며, 요청을 받는 연도 범위와 데이터 확보 범위는 다릅니다.

성공 응답 구조:

```json
{
  "answer": "검색된 자료에 근거한 답변 또는 추가 확인 안내",
  "sources": [
    {"title": "자료 제목", "page": 16, "url": null}
  ]
}
```

`success/data/error`로 감싸지 않습니다. Spring이 프론트에 응답할 때 공통 응답 형식을 붙입니다.
출처가 없으면 `sources: []`, 페이지·URL을 모르면 각각 `null`입니다.
여러 페이지는 페이지별 출처 항목으로 분리합니다. `"36-38"` 같은 비정수 표기는 임의 변환하지 않고 제목에 보존하며 `page`는 `null`로 반환합니다.

## 사용자 조건을 반영하는 방법

- 질문에서 추출한 조건에 별도 사용자 정보(`year/college/department`)를 보완합니다.
- `year`는 입학년도이고, 질문 속 `2026학년도 1학기` 같은 전공인정 조회 기간과 별개입니다.
- 질문의 명시적 조건과 사용자 정보가 충돌하면 HTTP 200으로 확인을 요청하고 출처는 비웁니다. 어느 조건도 임의 선택하지 않습니다.
- 여러 학번 범위를 질문하면서 하나의 `year`를 전달해도 확인을 요청합니다. 비교 질문에서는 `year`를 생략하거나 `null`로 보냅니다.
- 학과는 내부 검색의 `program` 조건에 반영합니다. 전공인정 조회에서도 다른 학과 기록을 섞지 않도록 필터링합니다.
- 등록되지 않은 사용자 조건을 조용히 제거하지 않습니다. 조건을 유지하여 자료 부족을 안내합니다.
- 학번에 따라 단과대 명칭이 다를 수 있습니다. 예를 들어 데이터상 국어국문학과는 2023학번의 `인문과학대학`, 2024학번의 `인문융합예술대학`을 구분합니다.
- 대화 기록을 전달하는 필드는 없습니다. 후속 질문에도 필요한 조건을 요청에 포함해야 합니다.

## 환경 설정

| 환경 변수 | 기본값 | 설명 |
|---|---|---|
| `RAG_USE_VECTOR` | `true` | `true/false`. false면 ChromaDB 검색 생략 |
| `RAG_TOP_K` | `5` | 벡터 근거 수, 1~20 |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama 서버 기본 주소. `/api/chat`은 코드에서 붙임 |
| `OLLAMA_MODEL` | `qwen3:0.6b` | 생성 모델 |
| `OLLAMA_TIMEOUT_SECONDS` | `120` | Ollama 응답 대기 시간, 1~600초 |

환경 변수는 셸에서 설정합니다. `.env` 자동 로드는 하지 않습니다.

`RAG_USE_VECTOR=false`는 벡터 검색만 생략합니다. 정확한 학점 조회 등은 Ollama 없이 응답하지만, 일부 설명형 질문은 구조화 근거를 사용해 Ollama를 호출할 수 있습니다.

학점등록·논문/인증등록·학사학위취득 유예 질문은 원본 JSON의 신청 조건·수강신청 여부·유예 기간을 직접 반환합니다.
`졸업 유예`, `논문등록`, 띄어 쓴 등록 명칭도 처리하며, 비교 질문은 요청한 등록 방식별 값을 함께 안내합니다.
원본에 없는 방식이나 기간은 임의 생성하지 않습니다. 심폐소생술·평점·정규 학기 기준도 적용 조건과 예외를 포함해 원본 값으로 직접 답합니다.

정확히 일치하는 과목·학과·학번·시험 공지가 없으면 유사 문서로 대신 답하지 않습니다.
그 외 설명형 질문에서 Ollama는 출처가 있는 원문의 ID만 선택하며, 서버가 선택된 원문 전체를 답변으로 구성합니다.
모델이 만든 자유 문장, 존재하지 않는 ID, 잘못된 JSON은 사용자 답변으로 반환하지 않고 확인 불가로 안내합니다.
이 방식은 표현의 자유도를 줄이는 대신 숫자·조건을 새로 만들어내는 경로를 제한합니다. 근거 선택의 관련성은 계속 평가해야 합니다.
변경 내용과 재현 사례는 [환각·오답 개선 기록](docs/ANSWER_GROUNDING_IMPROVEMENTS.md)을 참고하세요.

전체 RAG 실행에는 다음 준비가 필요합니다.

1. `requirements-rag.txt` 설치. 기존 ChromaDB·임베딩 환경과 호환되는 Python/라이브러리 버전을 사용합니다.
2. 프로젝트의 `vector_db`와 `sungshin_graduation_requirements` 컬렉션 준비.
3. 임베딩 모델 `intfloat/multilingual-e5-small` 준비. 첫 로딩에는 모델 다운로드가 필요할 수 있습니다.
4. Ollama 실행 및 `ollama pull qwen3:0.6b`로 모델 준비.
5. `RAG_USE_VECTOR=true`로 서버 재시작.

GitHub에는 `vector_db/`와 DB 압축본을 포함하지 않습니다. DB는 전처리 데이터와 모델에서 재생성되는 바이너리이며, 실행 중인 DB 파일을 Git으로 공유하지 않습니다.
새 환경에서는 아래처럼 생성하거나, 별도로 전달받은 압축본의 `vector_db/`를 프로젝트 폴더에 복원합니다. 복원할 때는 API 등 DB 사용 프로세스를 종료합니다.

```bash
# 설치된 전체 RAG 환경에서 최초 1회 생성 (이미 저장소에 있는 전처리 청크 사용)
python src/build_vector_db.py
```

새 DB를 처음 만들 때는 `src/build_vector_db.py`의 사용법을 확인하세요. 기존 DB가 있다면 보존하며, `--reset`으로 임의 초기화하지 않습니다.
서버는 시작할 때 구조화 데이터를 로드하고, 임베딩 모델은 첫 벡터 검색 때 로드합니다.
기본 벡터 모드에서 DB·검색 패키지가 없으면 `/chat`은 HTTP 503을 반환합니다. 자동으로 검색 모드를 바꾸지 않습니다.

검증한 환경은 Linux/WSL, Python 3.12.15이며 패키지 버전은 `requirements-runtime.lock.txt`에 기록했습니다.
이 목록의 `torch==2.15.0+cpu`는 PyTorch CPU 패키지 인덱스가 필요합니다. 해당 환경을 재현할 때는 다음처럼 설치합니다.

```bash
python -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements-runtime.lock.txt
```

`.runtime/ollama/`의 실행 파일과 모델은 이 PC용 별도 준비물입니다. `scripts/start_ollama.sh`는 그 로컬 실행 파일을 사용하므로 새 서버에는 해당 OS용 Ollama를 설치해 `ollama serve`와 `ollama pull qwen3:0.6b`로 준비합니다.
`scripts/start_api.sh`는 프로젝트의 `.venv-rag` 환경을 사용합니다. 다른 가상환경이라면 그 환경의 Python으로 위 Uvicorn 명령을 실행합니다.

## 상태와 오류

`GET /health`는 구조화 데이터 로드 상태, 벡터 컬렉션·임베딩 패키지 유무, Ollama `/api/tags`의 지정 모델 유무를 확인합니다.
전체 모드에서 벡터 또는 Ollama가 준비되지 않았거나, 벡터 생략 모드에서 Ollama가 준비되지 않았으면 HTTP 503과 `status: "degraded"`를 반환합니다.
벡터 생략 모드에서는 이 상태여도 Ollama가 필요 없는 구조화 질의는 처리할 수 있습니다.
이 점검은 임베딩 실행이나 실제 모델 생성까지 검증하지 않습니다. `/health`의 Ollama 점검은 최대 2초간 기다립니다.
구조화 원본·조회 파일이 없다면 시작 단계에서 실패합니다.

오류 본문:

```json
{"error":{"code":"AI_UNAVAILABLE","message":"AI 검색 또는 모델 서비스를 사용할 수 없습니다."}}
```

| HTTP | 코드 | 의미 |
|---|---|---|
| 400 | `INVALID_INPUT` | 빈 질문, 잘못된 JSON·자료형·길이·필드 |
| 503 | `AI_UNAVAILABLE` | 벡터 의존성 미준비 또는 Ollama 연결 실패 |
| 504 | `AI_TIMEOUT` | Ollama 호출 시간 초과 |
| 500 | `INTERNAL_ERROR` | 그 밖의 내부 오류. 상세 내용은 서버 로그에 기록 |

자료 미확보·조건 부족·조건 충돌은 장애가 아니므로 HTTP 200과 안내 답변으로 반환합니다.
라우팅 오류인 404/405 등은 프레임워크 기본 응답을 사용합니다.
`OLLAMA_TIMEOUT_SECONDS`는 모델 호출 제한이며, 요청 전체 제한이 아닙니다. 검색·초기 모델 로드·동시 요청 대기 시간이 추가될 수 있습니다.

## 백엔드 설정

같은 PC에서 실행하는 예시이며, 대기 시간은 초기 제안입니다.

```yaml
ai:
  server:
    url: "http://127.0.0.1:8000/chat"
    connect-timeout-ms: 3000
    read-timeout-ms: 180000
```

현재 Spring의 기본 읽기 제한은 15초이므로 조정이 필요합니다. 실측 후 프록시·프론트의 대기 시간도 함께 맞춥니다.
현재 Spring `ChatService`는 AI HTTP 오류·접속 실패·시간 초과에 대한 개별 변환이 없어 일반 500으로 처리될 수 있습니다.
백엔드에서 AI 오류를 읽고 사용자 API의 오류 코드로 변환해야 합니다.
세부 전달·협의 사항은 [BACKEND_API_HANDOFF.md](docs/BACKEND_API_HANDOFF.md)에 정리했습니다.

## 검증

새 질문 100개를 대상으로 한 분류별 통과율, 출처 검사, 응답 시간과 실패 사례는 [다양한 질문 성능 평가](docs/DIVERSE_QUESTION_EVALUATION.md)에 정리했습니다.
이 평가는 기존 회귀 검사와 별도로 작성한 질문을 실제 요청으로 실행하고, 실패도 그대로 보존합니다.

실제 DB·Ollama를 사용하는 로컬 검증과 보관:

```bash
# Linux/WSL CPU 환경 복원 시 사용. Python 3.12 가상환경을 먼저 준비합니다.
uv pip install --python .venv-rag/bin/python --torch-backend cpu -r requirements-runtime.lock.txt

# 터미널 1: 로컬 Ollama 실행 (준비된 .runtime/ollama 사용)
bash scripts/start_ollama.sh

# 터미널 2: 실제 벡터·출처·검색 확인
.venv-rag/bin/python scripts/validate_vector_db.py

# 실제 HTTP API를 임시 실행해 질의·생성·속도 확인. 종료 시 임시 API도 종료합니다.
.venv-rag/bin/python scripts/validate_local_rag.py

# 실제 검색·모델로 오답 및 유도 질문 16개 검사 (프로젝트 모델 캐시 사용)
HF_HUB_OFFLINE=1 HF_HOME="$PWD/.cache/huggingface" .venv-rag/bin/python scripts/validate_answer_grounding.py

# 일반 API 실행: 사용하는 동안 터미널을 유지합니다.
bash scripts/start_api.sh

# API와 DB 사용 프로세스를 종료한 뒤 압축·복원 검사
.venv-rag/bin/python scripts/package_vector_db.py
```

검증 스크립트는 프로젝트의 Hugging Face 캐시를 사용합니다. 임베딩 모델이 없으면 다운로드가 필요합니다.
DB는 `build_manifest.json`에 기록된 임베딩 모델 revision으로 검색합니다. DB 생성 데이터와 실행 코드의 SHA256도 검사합니다.
DB 압축본에는 가상환경·Ollama·모델 캐시가 들어가지 않습니다. 배포 시 현재 로컬 코드와 데이터를 함께 전달하고, 서버의 모델 실행 환경도 준비해야 합니다.
CPU용 Ollama 실행 파일은 이 PC에서 준비한 로컬 설치물입니다. 새 서버에는 해당 환경에 맞는 공식 Ollama를 설치할 수 있습니다.
고정 의존성 목록은 이 Linux/WSL CPU 환경에서 설치한 버전이며, 다른 OS에서는 별도 호환성 검증이 필요합니다.

```bash
.venv-api/bin/python -m pip install -r requirements-api-dev.txt
.venv-api/bin/python -m unittest discover -s tests -v
.venv-api/bin/python src/test_query_parser.py
.venv-api/bin/python src/test_retriever.py
.venv-api/bin/python src/test_answer_pipeline.py
.venv-api/bin/python src/test_final_regression.py
```

Windows에서는 실행 파일을 `.venv-api\Scripts\python.exe`로 바꿉니다.
HTTP 테스트는 실제 구조화 데이터와 RAG 답변·출처 생성을 사용합니다. 벡터·Ollama 외부 의존성과 장애 경로는 모의 응답으로 검증합니다.
실제 ChromaDB 검색 품질·Ollama 생성 품질·Spring 서버와의 통합은 별도 실행 환경에서 확인해야 합니다.

구현 참고: [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/), [오류 처리](https://fastapi.tiangolo.com/tutorial/handling-errors/), [HTTP 테스트](https://fastapi.tiangolo.com/tutorial/testing/).
