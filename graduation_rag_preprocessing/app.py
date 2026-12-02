from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag import DEFAULT_MODEL, build_answer  # noqa: E402
from retriever import GraduationRetriever  # noqa: E402
from source_formatter import SourceFormatter  # noqa: E402

OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"

st.set_page_config(
    page_title="성신여대 졸업요건 챗봇",
    page_icon="🎓",
    layout="centered",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner="졸업요건 데이터와 검색기를 불러오는 중입니다...")
def load_engine() -> tuple[GraduationRetriever, SourceFormatter]:
    return GraduationRetriever(PROJECT_ROOT), SourceFormatter(PROJECT_ROOT)


def ollama_status(model: str = DEFAULT_MODEL) -> tuple[bool, str]:
    request = urllib.request.Request(OLLAMA_TAGS_URL, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        models = [str(item.get("name", "")) for item in payload.get("models", [])]
        matching = any(name == model or name.startswith(model + ":") for name in models)
        if matching:
            return True, f"Ollama 실행 중 · {model} 사용 가능"
        return False, f"Ollama는 실행 중이지만 {model} 모델이 설치되어 있지 않습니다. `ollama pull {model}`을 실행하세요."
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return False, "Ollama 서버에 연결할 수 없습니다. Ollama 앱을 실행하거나 `ollama serve`를 실행하세요."


def vector_store_status(retriever: GraduationRetriever) -> tuple[bool, str]:
    try:
        collection = retriever._get_collection()
        if collection is None:
            return False, "ChromaDB 컬렉션을 찾을 수 없습니다."
        count = collection.count()
        if count <= 0:
            return False, "ChromaDB 컬렉션은 있지만 저장된 청크가 없습니다."
        return True, f"ChromaDB 연결 완료 · 검색 청크 {count:,}개"
    except Exception as exc:
        return False, f"ChromaDB를 사용할 수 없습니다: {exc}"


def source_caption(source: dict[str, Any]) -> str:
    title = str(source.get("title") or "제목 미기록 자료")
    page = source.get("page")
    if page is None:
        suffix = f" (총 {source['pages_total']}쪽; 개별 페이지 미기록)" if source.get("pages_total") else " (개별 페이지 미기록)"
    elif isinstance(page, (list, tuple)):
        suffix = ", " + ", ".join(str(x) for x in page) + "페이지"
    else:
        suffix = f", {page}페이지"
    return title + suffix


def render_sources(result: dict[str, Any]) -> None:
    sources = result.get("sources") or []
    with st.expander("📚 답변 근거 및 출처", expanded=bool(sources)):
        if not sources:
            st.caption("이 답변에는 별도로 연결할 수 있는 원문 출처 메타데이터가 없습니다. 자료 범위 안내 또는 미확보 상태를 설명한 답변일 수 있습니다.")
            return
        for index, source in enumerate(sources, 1):
            caption = source_caption(source)
            url = source.get("url")
            if url:
                st.markdown(f"{index}. [{caption}]({url})")
            else:
                st.markdown(f"{index}. {caption}")


def render_debug(result: dict[str, Any], retrieval: dict[str, Any]) -> None:
    with st.expander("검색 상세 정보 (개발·검증용)"):
        parsed = result.get("parsed") or {}
        st.markdown("**질문 의도**")
        st.code(str(parsed.get("intent", "unknown")), language="text")
        st.markdown("**추출된 사용자 조건**")
        st.json(parsed.get("filters") or {})
        st.markdown("**검색 상태 및 결과 수**")
        st.json({
            "status": result.get("status"),
            "structured_matches": result.get("structured_match_count"),
            "vector_evidence": result.get("vector_evidence_count"),
            "missing_required": retrieval.get("missing_required", []),
            "notes": retrieval.get("notes", []),
        })


def answer_one(query: str, use_vector: bool, top_k: int, model: str) -> tuple[dict[str, Any], dict[str, Any]]:
    retriever, formatter = load_engine()
    retrieval = retriever.retrieve(query, top_k=top_k, structured_only=not use_vector)
    result = build_answer(query, retrieval, formatter, model=model)
    return result, retrieval


st.title("🎓 성신여대 졸업요건 챗봇")
st.caption("학번·학과 조건을 반영해 졸업요건 자료를 검색하고, 근거와 출처를 함께 안내합니다.")
st.info("이 챗봇은 공개된 졸업요건 자료를 바탕으로 한 참고용 도구입니다. 개인별 이수 내역·예외·최신 학과 공지는 성신포탈 및 소속 학과에서 최종 확인하세요.")

with st.sidebar:
    st.subheader("시스템 상태")
    try:
        retriever, _ = load_engine()
        st.success("졸업요건 데이터 로드 완료")
    except Exception as exc:  # show actionable errors instead of crashing the UI
        st.error("졸업요건 데이터를 불러오지 못했습니다.")
        st.code(str(exc))
        st.stop()

    model = st.text_input("로컬 LLM 모델", value=DEFAULT_MODEL, help="기본 모델: Qwen3 0.6B")
    ollama_ok, ollama_message = ollama_status(model.strip() or DEFAULT_MODEL)
    if ollama_ok:
        st.success(ollama_message)
    else:
        st.warning(ollama_message)

    vector_ok, vector_message = vector_store_status(retriever)
    if vector_ok:
        st.success(vector_message)
    else:
        st.warning(vector_message)
        st.caption("구조화 JSON으로 확인 가능한 질문은 계속 사용할 수 있습니다. 벡터 검색이 필요한 설명형 질문은 근거가 제한될 수 있습니다.")

    use_vector = st.checkbox("ChromaDB 벡터 검색 사용", value=vector_ok, disabled=not vector_ok)
    top_k = st.slider("벡터 검색 근거 수", min_value=1, max_value=8, value=5, disabled=not use_vector)

    if st.button("대화 초기화", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("질문 예시")
    examples = [
        "2023학번 인문과학대학 졸업학점 기준을 알려줘",
        "AI융합학부 학생이 이수해야 하는 지정 교양과목은?",
        "2026학년도 1학기 AZ001500 인문 고전의 이해는 인문과학대학 국어국문학과에서 전공인정돼?",
        "식품영양학과 2025학년도 2학기 졸업시험 합격 기준은?",
        "졸업할 때 총학점만 채우면 졸업할 수 있어?",
    ]
    for idx, example in enumerate(examples):
        if st.button(example, key=f"example_{idx}", use_container_width=True):
            st.session_state.pending_query = example
            st.rerun()

    st.divider()
    st.caption("자료 범위 및 주의사항")
    st.caption("• 졸업요건 데이터: 2021~2025학번 중심")
    st.caption("• 전공인정 조회: 2026학년도 1·2학기 자료")
    st.caption("• 모든 학과의 전공필수 전체 목록이 확보된 것은 아닙니다.")
    st.caption("• 개인별 이수 내역·편입·재입학·소속 변경 등은 포탈 또는 학과 확인이 필요합니다.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("result"):
            render_sources(message["result"])
            if message.get("retrieval"):
                render_debug(message["result"], message["retrieval"])

pending = st.session_state.pop("pending_query", None)
query = pending or st.chat_input("예: 2023학번 인문과학대학의 졸업 총학점은?")

if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("졸업요건 근거를 검색하고 답변을 작성하고 있습니다..."):
            try:
                result, retrieval = answer_one(query, use_vector, top_k, model.strip() or DEFAULT_MODEL)
                st.markdown(result["answer"])
                render_sources(result)
                render_debug(result, retrieval)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["answer"],
                    "result": result,
                    "retrieval": retrieval,
                })
            except ConnectionError as exc:
                message = (
                    "관련 자료를 검색했지만 로컬 LLM에 연결하지 못했습니다. "
                    "Ollama가 실행 중인지, 모델명이 설치된 모델과 일치하는지 확인해 주세요.\n\n"
                    f"상세 내용: {exc}"
                )
                st.error(message)
                st.session_state.messages.append({"role": "assistant", "content": message})
            except FileNotFoundError as exc:
                message = f"필수 데이터 파일을 찾을 수 없습니다. 프로젝트 폴더 구조를 확인해 주세요.\n\n{exc}"
                st.error(message)
                st.session_state.messages.append({"role": "assistant", "content": message})
            except Exception as exc:
                message = f"질문 처리 중 오류가 발생했습니다: {type(exc).__name__}: {exc}"
                st.error(message)
                st.session_state.messages.append({"role": "assistant", "content": message})
