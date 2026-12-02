# 성신여대 졸업요건 챗봇 — 로컬 실행본

Spring 백엔드와 연결하는 Python HTTP API 실행 방법은 [README_API.md](README_API.md), 전달·협의 사항은 [BACKEND_API_HANDOFF.md](docs/BACKEND_API_HANDOFF.md)를 참고하세요.

이 프로젝트는 기존 졸업요건 통합 JSON, 전처리 결과, ChromaDB, Ollama의 `qwen3:0.6b` 모델을 연결한 로컬 브라우저 챗봇입니다.

## 1. Windows에서 실행하는 방법

1. `성신여대_졸업요건_RAG_최종챗봇_로컬실행본.zip`을 다운로드합니다.
2. ZIP을 기존 프로젝트의 상위 폴더인 `Downloads\graduation_rag_setup`에 압축 해제합니다.
   - 기존 `graduation_rag_setup\graduation_rag_preprocessing` 폴더에 파일을 덮어씁니다.
   - 기존 `.venv`와 `vector_db` 폴더는 ZIP에 포함하지 않았으므로 삭제되거나 덮어써지지 않습니다.
3. `graduation_rag_preprocessing\start_chatbot.bat` 파일을 더블클릭합니다.
4. 상태 점검이 통과하면 브라우저에서 `http://127.0.0.1:8501`을 엽니다.
5. 종료할 때는 실행된 검은색 창에서 `Ctrl+C`를 누릅니다.

첫 실행 시 Streamlit이 설치되어 있지 않으면 스크립트가 `requirements-chatbot.txt`를 이용해 설치합니다. RAG 라이브러리도 빠져 있으면 `requirements-rag.txt`로 설치를 시도합니다.

## 2. 필요한 로컬 구성

- Windows 10/11
- Python 가상환경: `.venv`
- ChromaDB + Sentence Transformers
- 기존 ChromaDB 컬렉션: `sungshin_graduation_requirements`
- Ollama 및 모델 `qwen3:0.6b`

Ollama 모델이 없는 경우 PowerShell에서 다음을 실행합니다.

```powershell
ollama pull qwen3:0.6b
```

브라우저 앱은 PC 내부의 `127.0.0.1`에서만 실행되므로 인터넷에 공개되는 서비스가 아닙니다.

## 3. 명령줄 테스트

프로젝트 폴더에서 PowerShell을 열고 실행합니다.

```powershell
$py = ".\.venv\Scripts\python.exe"

# 필수 구성 상태 점검
& $py .\src\health_check.py

# 전체 23개 질문의 구조화 검색·답변·출처 회귀 테스트
& $py .\src\test_final_regression.py

# 개별 질문 테스트 (벡터 검색 포함)
& $py .\src\rag.py --query "2023학번 인문과학대학 졸업학점 기준을 알려줘"
```

## 4. 데이터 범위와 한계

- 졸업학점·졸업요건: 2021~2025학번을 중심으로 정리된 2026학년도 졸업가이드 기반 데이터입니다.
- 2021학번과 2022학번은 원문 가이드에서 동일한 표를 공유하는 경우가 있습니다. 답변에 해당 표 범위를 표시합니다.
- 2026년 전공인정 자료는 2026학년도 1학기와 2학기 조회 기록입니다. 2021~2025학년도 과거 전공인정 내역으로 대체하지 않습니다.
- 공개 교육과정 스냅샷은 모든 학과·학번의 전공필수 전체 목록을 보장하지 않습니다.
- 학과별 졸업시험·졸업방식 자료도 일부 학과와 공지 기간에 한정됩니다.
- 개인별 수강·성적·편입·재입학·전과·복수전공 이력은 연결되어 있지 않습니다.

따라서 챗봇은 공식 포탈의 개인별 졸업사정 결과를 대체하지 않습니다. 자료에 없는 내용은 임의 추정하지 않고 확인 필요 또는 자료 미확보로 안내하도록 설계했습니다. 실제 졸업 여부와 개인별 예외는 성신포탈 및 소속 학과에서 최종 확인해야 합니다.

## 5. ChromaDB 관련 주의

이 ZIP에는 사용자 PC에 이미 구축한 `vector_db`를 포함하지 않았습니다. 기존 DB를 보존하기 위한 의도적인 조치입니다. `build_vector_db.py --reset`은 기존 컬렉션을 삭제하고 다시 만드므로, 별도로 필요하다는 판단이 없으면 실행하지 마세요.

만약 새 PC에서 처음부터 벡터 DB를 만들 경우에만 다음을 실행합니다.

```powershell
& $py .\src\build_vector_db.py --reset
```

## 6. 테스트 범위

`src/test_final_regression.py`는 23개 골든 질문을 대상으로 질문 조건 추출, 구조화 데이터 조회, 정형 답변, 출처 연결을 검증합니다. 이 오프라인 테스트는 ChromaDB 유사도 순위나 Ollama의 비정형 생성 답변 품질을 대신 평가하지 않습니다. 실제 PC에서 UI를 사용하면서 새로운 질문·답변을 추가로 확인하는 것이 좋습니다.
