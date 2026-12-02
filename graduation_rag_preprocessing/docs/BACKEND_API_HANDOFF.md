# 백엔드 전달 및 협의 메모

작성일: 2026-12-02

## 구현 기준과 완료 범위

- 기준: GitHub `backend` 브랜치 커밋 `4712745`의 `ChatRequest`, `AiServerResponseDto`, `ChatSourceDto`, `ChatService`.
- Python `POST /chat`에서 기존 Retriever와 RAG 답변·출처 생성 함수를 호출하도록 연결함.
- Python `GET /health`, Swagger `/docs`, OpenAPI `/openapi.json` 제공.
- 기존 Streamlit UI는 `app.py`, HTTP API는 `api.py`로 실행.
- 저장소의 `AI` 브랜치에서 `graduation_rag_preprocessing/` 폴더를 사용함. 저장소를 받은 뒤 이 폴더로 이동하여 실행.
- 백엔드 코드는 수정하지 않음. Spring 성공 DTO를 바꾸지 않고 연결 가능한 형식으로 구현함.

## 백엔드에 전달할 API 규격

Python 경로: `POST /chat`.
Spring의 프론트용 경로는 기존 `POST /api/chat` 유지.

요청:

```json
{
  "question": "졸업하려면 총 몇 학점이 필요해?",
  "year": 2023,
  "college": "인문과학대학",
  "department": "국어국문학과"
}
```

- `question` 필수, 공백 제거 후 1~4,000자.
- `year`는 입학년도 정수 또는 null. 질문에 쓰인 전공인정 조회 학년도와 구분.
- `college/department`는 각 최대 100자 문자열 또는 null. 생략·빈 문자열 허용.
- 정의되지 않은 필드는 HTTP 400.
- 질문의 조건과 별도 조건이 충돌하면 HTTP 200으로 확인 요청. 범위 비교 질문은 단일 `year`를 생략/null로 전달.
- 문자열 단과대·학과 명칭은 해당 학번의 데이터와 맞아야 함. 예: 국어국문학과의 2023학번은 `인문과학대학`, 2024학번은 `인문융합예술대학`.

성공 응답 구조:

```json
{
  "answer": "자료에 근거한 답변",
  "sources": [
    {"title": "자료 제목", "page": 16, "url": null}
  ]
}
```

- Python 응답은 `answer/sources`를 직접 반환. Spring에서 `ApiResponse`로 감쌈.
- 출처 미확보는 빈 목록. 페이지·URL 미기록은 null.
- 복수 페이지는 동일 문서의 페이지별 항목으로 분리하여 `Integer page` 유지.
- 비정수 페이지 표기는 제목에 보존하고 `page: null`. 임의로 첫 페이지를 선택하지 않음.
- 조건 부족·자료 부족·조건 충돌은 정상 답변으로 안내함. 기계가 읽는 상태 필드는 현재 응답 DTO에 없으므로 추가하지 않음.

## 백엔드에서 해야 할 작업

1. `ai.server.url`에 Python API 전체 주소(`/chat` 포함) 설정.
2. 기존 15초 읽기 제한 조정. Python의 Ollama 기본 대기는 120초이며, Spring 180초를 초기 제안으로 삼되 실측 후 확정.
3. AI의 400/503/504/500 응답, 접속 실패, 백엔드 자체 시간 초과를 프론트용 오류로 변환.
4. 실제 Spring `POST /api/chat` → Python `POST /chat` 성공·실패 통합 테스트.

같은 PC에서 실행할 때의 설정 제안:

```yaml
ai:
  server:
    url: "http://127.0.0.1:8000/chat"
    connect-timeout-ms: 3000
    read-timeout-ms: 180000
```

Spring과 Python이 다른 PC/컨테이너에서 실행되면 접근 가능한 호스트 주소로 변경해야 함.

## 아직 합의해야 하는 항목

아래는 Python 쪽에 구현한 기본 규칙과 제안이며 팀 합의 완료를 의미하지 않음.

| 항목 | 현재 구현 또는 제안 | 합의할 결정 |
|---|---|---|
| 실행 주소·배포 | Python 8000 포트, `/chat` | 담당 PC/서버, 접근 가능한 주소, 내부 접근 제어 |
| 조건 충돌 | 200 + 확인 안내, sources 빈 목록 | 이 정책을 유지할지, 질문 조건 우선으로 바꿀지 |
| 출처 | 페이지별 항목, page/url null 허용 | 현재 DTO 유지와 프론트의 중복 문서·null 표시 처리 확인 |
| 오류 | 아래 HTTP 코드와 error 객체 | Spring의 오류 코드·상태 변환 및 사용자 안내 문구 |
| 대기 시간 | Ollama 120초, Spring 180초 제안 | 실제 검색·모델 응답 시간 측정 후 프론트/프록시 포함 확정 |
| 데이터 명칭 | 전달받은 조건을 검색에 사용 | 학번별 단과대·학과 명칭과 선택 목록을 일치시킬 기준 |
| 배포 데이터 | 기존 JSON·전처리 결과·벡터 DB 사용 | DB 준비/업데이트 담당과 실행 환경 |

`status` 같은 상태 필드 추가, 대화 이력 전달, 스트리밍은 현재 계약에 포함하지 않음. 필요하면 양쪽 DTO를 함께 확장해야 함.
후속 질문에 사용자 조건을 계속 전달해야 하며, 서버가 대화 이력을 기억하지 않음.

오류 응답:

```json
{"error":{"code":"AI_UNAVAILABLE","message":"AI 검색 또는 모델 서비스를 사용할 수 없습니다."}}
```

| HTTP | AI 코드 | 발생 조건 |
|---|---|---|
| 400 | `INVALID_INPUT` | 입력 검증 실패 |
| 503 | `AI_UNAVAILABLE` | 벡터 의존성 미준비·모델 서버 연결 실패 |
| 504 | `AI_TIMEOUT` | Ollama 호출 시간 초과 |
| 500 | `INTERNAL_ERROR` | 그 밖의 내부 오류 |

현재 Spring은 이 오류들을 구분하는 처리가 없어 일반 500으로 반환할 수 있음.
Python의 120초는 Ollama 호출 대기 제한이며 검색·모델 초기 로딩·동시 요청 대기를 포함하는 요청 전체 제한이 아님.

## 실행 환경과 검증 범위

- API용 `.venv-api`에 HTTP 의존성 설치.
- API 연동 테스트 22개 통과. 실제 구조화 데이터를 사용하고, 벡터 검색·Ollama 전송·시간 초과 등 외부 의존성은 모의 검증.
- 기존 파서 23개, Retriever 8개, 답변·출처 3개, 최종 구조화 회귀 23개 검증.
- 현재 작업 환경에는 프로젝트 `vector_db`와 Ollama 실행 구성이 없어 실제 벡터 검색·생성 모델·Spring까지 이어지는 통합 검증은 미수행.
- 우선 `RAG_USE_VECTOR=false`로 실행하면 정형 학점 질의의 HTTP 연동을 확인할 수 있음.
- `RAG_USE_VECTOR=false`여도 일부 설명형 질문은 Ollama를 사용할 수 있음.
- `/health`는 Ollama가 준비되지 않으면 503/degraded. 이때도 Ollama가 필요 없는 구조화 질의는 처리 가능.
- 실행 방법과 테스트 명령: [README_API.md](../README_API.md).
