"""Spring ChatRequest / AiServerResponseDto compatible RAG HTTP service.

Run: python -m uvicorn api:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
import urllib.error
import urllib.request
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from rag import DEFAULT_MODEL, build_answer  # noqa: E402
from retriever import GraduationRetriever  # noqa: E402
from source_formatter import SourceFormatter  # noqa: E402

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Settings:
    use_vector: bool = True
    top_k: int = 5
    model: str = DEFAULT_MODEL
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_timeout_seconds: int = 120

    @classmethod
    def from_env(cls) -> Settings:
        flag = os.getenv("RAG_USE_VECTOR", "true").lower().strip()
        if flag not in {"true", "false"}:
            raise ValueError("RAG_USE_VECTOR는 true 또는 false여야 합니다.")
        settings = cls(
            use_vector=flag == "true",
            top_k=int(os.getenv("RAG_TOP_K", "5")),
            model=os.getenv("OLLAMA_MODEL", DEFAULT_MODEL).strip(),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
            ollama_timeout_seconds=int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120")),
        )
        if not 1 <= settings.top_k <= 20 or not 1 <= settings.ollama_timeout_seconds <= 600:
            raise ValueError("RAG_TOP_K는 1~20, OLLAMA_TIMEOUT_SECONDS는 1~600 범위여야 합니다.")
        if not settings.model or not settings.ollama_base_url.startswith(("http://", "https://")):
            raise ValueError("OLLAMA_MODEL과 OLLAMA_BASE_URL 설정을 확인하세요.")
        return settings


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=4000)
    year: int | None = Field(default=None, strict=True, ge=2000, le=2099,
                             description="입학년도. 전공인정 조회 학년도와 구분합니다.")
    college: str | None = Field(default=None, max_length=100)
    department: str | None = Field(default=None, max_length=100)

    @field_validator("college", "department")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        return value or None


class ChatSource(BaseModel):
    title: str
    page: int | None
    url: str | None


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource]


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: str
    structured_data: bool
    vector_enabled: bool
    vector_ready: bool | None
    ollama_ready: bool
    model: str


class DependencyUnavailable(Exception):
    pass


def map_sources(sources: list[dict[str, Any]]) -> list[ChatSource]:
    """Keep every verified page while satisfying Java's nullable Integer page.

    Labels such as '36-38' remain in the title; do not guess page integers.
    """
    result: list[ChatSource] = []
    seen: set[tuple[str, int | None, str | None]] = set()
    for source in sources:
        title = str(source.get("title") or "제목 미기록 자료")
        url = source.get("url") or None
        pages = source.get("page")
        pages = pages if isinstance(pages, (list, tuple)) else [pages]
        for raw_page in pages or [None]:
            item_title = title
            page: int | None = None
            if isinstance(raw_page, int) and not isinstance(raw_page, bool) and raw_page > 0:
                page = raw_page
            elif isinstance(raw_page, str) and re.fullmatch(r"[0-9]+", raw_page.strip()):
                number = int(raw_page.strip())
                page = number if number > 0 else None
            elif raw_page not in (None, ""):
                item_title += f" (원문 페이지 표기: {raw_page})"
            key = (item_title, page, url)
            if key not in seen:
                seen.add(key)
                result.append(ChatSource(title=item_title, page=page, url=url))
    return result


class RagEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.retriever = GraduationRetriever(PROJECT_ROOT)
        self.formatter = SourceFormatter(PROJECT_ROOT)
        self._retrieval_lock = Lock()

    def vector_ready(self) -> bool:
        collection = self.retriever._get_collection()
        if collection is None or collection.count() == 0:
            return False
        # A collection without the embedding library cannot serve vector queries.
        from importlib.util import find_spec
        return find_spec("sentence_transformers") is not None

    def ollama_ready(self) -> bool:
        try:
            with urllib.request.urlopen(self.settings.ollama_base_url + "/api/tags", timeout=2) as response:
                payload = json.load(response)
            names = {item.get("name") for item in payload.get("models", [])}
            model = self.settings.model
            return model in names or (":" not in model and model + ":latest" in names)
        except (OSError, ValueError, TypeError, AttributeError):
            return False

    def answer(self, request: ChatRequest) -> ChatResponse:
        # Serialize lazy embedding/Chroma access; LLM calls run outside this lock.
        with self._retrieval_lock:
            if self.settings.use_vector and not self.vector_ready():
                raise DependencyUnavailable("벡터 DB 또는 임베딩 라이브러리가 준비되지 않았습니다.")
            retrieval = self.retriever.retrieve(
                request.question,
                top_k=self.settings.top_k,
                structured_only=not self.settings.use_vector,
                context={"year": request.year, "college": request.college, "department": request.department},
            )
        result = build_answer(
            request.question, retrieval, self.formatter,
            model=self.settings.model, timeout=self.settings.ollama_timeout_seconds,
            ollama_url=self.settings.ollama_base_url + "/api/chat",
        )
        return ChatResponse(answer=result["answer"], sources=map_sources(result["sources"]))


def get_engine(request: Request) -> RagEngine:
    return request.app.state.engine


def error_response(status: int, code: str, message: str) -> JSONResponse:
    body = ErrorResponse(error=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status, content=body.model_dump())


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        application.state.engine = RagEngine(settings or Settings.from_env())
        yield

    application = FastAPI(
        title="졸업요건 AI API", version="1.0.0", lifespan=lifespan,
        description="Spring 백엔드에서 호출하는 RAG API. 성공 응답은 answer와 sources를 직접 반환합니다.",
    )

    @application.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _exc: RequestValidationError):
        return error_response(400, "INVALID_INPUT", "질문과 사용자 조건의 필드·자료형·길이를 확인해 주세요.")

    @application.post("/chat", response_model=ChatResponse, responses={
        400: {"model": ErrorResponse}, 500: {"model": ErrorResponse},
        503: {"model": ErrorResponse}, 504: {"model": ErrorResponse},
    })
    def chat(body: ChatRequest, engine: Annotated[RagEngine, Depends(get_engine)]) -> ChatResponse | JSONResponse:
        try:
            return engine.answer(body)
        except TimeoutError:
            return error_response(504, "AI_TIMEOUT", "AI 모델의 응답 대기 시간이 초과되었습니다.")
        except (DependencyUnavailable, ConnectionError):
            logger.warning("RAG dependency unavailable", exc_info=True)
            return error_response(503, "AI_UNAVAILABLE", "AI 검색 또는 모델 서비스를 사용할 수 없습니다.")
        except Exception:
            logger.exception("RAG request failed")
            return error_response(500, "INTERNAL_ERROR", "AI 서버 내부 오류가 발생했습니다.")

    @application.get("/health", response_model=HealthResponse, responses={503: {"model": HealthResponse}})
    def health(engine: Annotated[RagEngine, Depends(get_engine)]) -> JSONResponse:
        try:
            with engine._retrieval_lock:
                vector_ready = engine.vector_ready() if engine.settings.use_vector else None
        except Exception:
            vector_ready = False
        ollama_ready = engine.ollama_ready()
        ready = vector_ready is not False and ollama_ready
        body = HealthResponse(
            status="ok" if ready else "degraded", structured_data=True,
            vector_enabled=engine.settings.use_vector, vector_ready=vector_ready,
            ollama_ready=ollama_ready, model=engine.settings.model,
        )
        return JSONResponse(status_code=200 if ready else 503, content=body.model_dump())

    def openapi_schema() -> dict[str, Any]:
        if application.openapi_schema is None:
            schema = get_openapi(
                title=application.title, version=application.version,
                description=application.description, routes=application.routes,
            )
            # Input validation uses our 400 handler, not FastAPI's default 422.
            schema["paths"]["/chat"]["post"]["responses"].pop("422", None)
            application.openapi_schema = schema
        return application.openapi_schema

    application.openapi = openapi_schema
    return application


app = create_app()
