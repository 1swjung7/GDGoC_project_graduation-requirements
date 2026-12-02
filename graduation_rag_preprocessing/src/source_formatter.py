"""Resolve source IDs to readable source titles and citation details.

Only uses source metadata present in the structured records or source registry.
Missing page numbers are never guessed. Repeated references to the same source
are merged so one citation can carry multiple verified pages.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_CANDIDATES = [
    PROJECT_ROOT / "data" / "raw" / "graduation_requirements_2021_2025.json",
    PROJECT_ROOT / "data" / "raw" / "성신여대_2021-2025학번_졸업요건_전공인정_통합_검증본.json",
]


def _first_nonempty(*values: Any) -> Any:
    for value in values:
        if value not in (None, "", [], {}):
            return value
    return None


def _pages(value: Any) -> list[Any]:
    if value in (None, "", [], {}):
        return []
    raw = value if isinstance(value, (list, tuple, set)) else [value]
    result: list[Any] = []
    for page in raw:
        if page in (None, "", [], {}):
            continue
        if page not in result:
            result.append(page)
    return result


def _metadata_values(value: Any) -> list[Any]:
    """Read native lists, JSON-encoded lists and preprocessing's pipe fields."""
    if value in (None, "", [], {}):
        return []
    if isinstance(value, (list, tuple)):
        return [item for item in value if item not in (None, "")]
    if isinstance(value, str):
        if value.lstrip().startswith("["):
            try:
                decoded = json.loads(value)
            except json.JSONDecodeError:
                pass
            else:
                if isinstance(decoded, list):
                    return _metadata_values(decoded)
        return [item.strip() for item in value.split("|") if item.strip()]
    return [value]


class SourceFormatter:
    def __init__(self, project_root: Path | None = None):
        self.root = project_root or PROJECT_ROOT
        self.raw = self._load_raw()
        self.source_registry = {
            str(item.get("source_id")): item
            for item in (self.raw.get("sources") or [])
            if item.get("source_id")
        }

    def _load_raw(self) -> dict[str, Any]:
        candidates = [self.root / "data" / "raw" / p.name for p in RAW_CANDIDATES]
        raw_dir = self.root / "data" / "raw"
        path = next((p for p in candidates if p.exists()), None)
        if path is None and raw_dir.exists():
            path = next(iter(sorted(raw_dir.glob("*.json"))), None)
        if path is None:
            raise FileNotFoundError("원본 통합 JSON을 찾을 수 없습니다: data/raw/*.json")
        return json.loads(path.read_text(encoding="utf-8-sig"))

    def resolve(self, source_id: str | None, direct: dict[str, Any] | None = None) -> dict[str, Any] | None:
        direct = direct or {}
        registry = self.source_registry.get(str(source_id)) if source_id else {}
        registry = registry or {}
        title = _first_nonempty(
            direct.get("document"), direct.get("title"),
            registry.get("title"), direct.get("source_title"),
        )
        url = _first_nonempty(direct.get("url"), registry.get("url"))
        if not title and url and "17926/subview.do" in str(url):
            title = "성신여자대학교 교육과정 안내"
        page = _first_nonempty(direct.get("page"), direct.get("source_page"))
        pages_total = registry.get("pages")
        source_type = registry.get("type")
        if not any((source_id, title, url)):
            return None
        return {
            "source_id": source_id,
            "title": title or (f"출처 ID {source_id}" if source_id else "제목 미기록 자료"),
            "page": page,
            "url": url,
            "pages_total": pages_total,
            "type": source_type,
            "page_status": "exact" if page is not None else "not_recorded",
        }

    @staticmethod
    def _merge_source(sources: list[dict[str, Any]], source: dict[str, Any]) -> None:
        """Merge citations by stable source ID, otherwise title+URL."""
        source_id = str(source.get("source_id") or "")
        title = str(source.get("title") or "")
        url = str(source.get("url") or "")
        key = ("id", source_id) if source_id else ("title_url", title, url)
        for existing in sources:
            existing_id = str(existing.get("source_id") or "")
            existing_title = str(existing.get("title") or "")
            existing_url = str(existing.get("url") or "")
            existing_key = ("id", existing_id) if existing_id else ("title_url", existing_title, existing_url)
            if existing_key != key:
                continue
            merged_pages = _pages(existing.get("page")) + [p for p in _pages(source.get("page")) if p not in _pages(existing.get("page"))]
            if merged_pages:
                existing["page"] = merged_pages[0] if len(merged_pages) == 1 else merged_pages
                existing["page_status"] = "exact"
            if not existing.get("url") and source.get("url"):
                existing["url"] = source["url"]
            if not existing.get("pages_total") and source.get("pages_total"):
                existing["pages_total"] = source["pages_total"]
            if not existing.get("type") and source.get("type"):
                existing["type"] = source["type"]
            return
        sources.append(source)

    def collect(self, retrieval: dict[str, Any]) -> list[dict[str, Any]]:
        sources: list[dict[str, Any]] = []

        for item in retrieval.get("structured_matches") or []:
            record = item.get("record") or {}
            direct = item.get("source") if isinstance(item.get("source"), dict) else {}
            nested = record.get("source") if isinstance(record.get("source"), dict) else {}
            source_id = _first_nonempty(
                direct.get("source_id"), record.get("source_id"), nested.get("source_id")
            )
            merged_direct = {
                "document": _first_nonempty(direct.get("document"), nested.get("document")),
                "title": _first_nonempty(direct.get("title"), nested.get("title")),
                "page": _first_nonempty(direct.get("page"), nested.get("page")),
                "url": _first_nonempty(direct.get("url"), nested.get("url"), record.get("source_url"), record.get("url")),
            }
            # Records that retain the source guide title but not its exact page
            # can still be cited by title; do not infer a page number.
            if not merged_direct["document"]:
                merged_direct["document"] = record.get("source_guide") or record.get("source_title")
            if not merged_direct["url"]:
                merged_direct["url"] = record.get("source_url")
            resolved = self.resolve(str(source_id) if source_id else None, merged_direct)
            if resolved:
                self._merge_source(sources, resolved)
            elif item.get("record_type") == "major_required_course_coverage_by_cohort":
                fallback = self.resolve(None, {
                    "document": "성신여자대학교 교육과정 안내",
                    "url": "https://www.sungshin.ac.kr/main_kor/17926/subview.do",
                })
                if fallback:
                    self._merge_source(sources, fallback)

        for item in retrieval.get("vector_evidence") or []:
            for source in self._vector_sources(item.get("metadata") or {}):
                self._merge_source(sources, source)
        return sources

    def _vector_sources(self, metadata: dict[str, Any]) -> list[dict[str, Any]]:
        ids = _metadata_values(metadata.get("source_ids"))
        titles = _metadata_values(metadata.get("source_titles"))
        urls = _metadata_values(metadata.get("source_urls"))
        pages = _metadata_values(metadata.get("source_pages"))
        sources: list[dict[str, Any]] = []

        for source_id in ids:
            # Registry identity is authoritative; flattened fields need not align.
            direct = {"document": titles[0]} if len(ids) == len(titles) == 1 and str(source_id) not in self.source_registry else {}
            resolved = self.resolve(str(source_id), direct)
            if resolved:
                self._merge_source(sources, resolved)
        for title in titles:
            if any(source["title"] == title for source in sources):
                continue
            matches = [source_id for source_id, source in self.source_registry.items() if source.get("title") == title]
            resolved = self.resolve(matches[0] if len(matches) == 1 else None, {"document": title})
            if resolved:
                self._merge_source(sources, resolved)

        # A single title/ID and URL are unambiguous. Keep standalone URLs too,
        # including chunks with no title at all. Never guess a URL/title pairing
        # across multiple independently flattened fields.
        if len(sources) == len(urls) == 1 and not sources[0].get("url"):
            sources[0]["url"] = urls[0]
        for url in urls:
            if any(source.get("url") == url for source in sources):
                continue
            matches = [source_id for source_id, source in self.source_registry.items() if source.get("url") == url]
            resolved = self.resolve(matches[0] if len(matches) == 1 else None, {"url": url})
            if resolved:
                self._merge_source(sources, resolved)

        if len(sources) == 1 and pages:
            # With several documents, deduplicated page metadata cannot tell
            # which page belongs to which document; leave page unknown then.
            normalized = [int(page) if isinstance(page, str) and page.isdigit() else page for page in pages]
            unique = _pages(normalized)
            sources[0]["page"] = unique[0] if len(unique) == 1 else unique
            sources[0]["page_status"] = "exact"
        return sources

    @staticmethod
    def render(sources: list[dict[str, Any]]) -> str:
        if not sources:
            return "출처: 검색된 자료에 별도 출처 정보가 기록되어 있지 않습니다."
        lines = ["[확인된 출처]"]
        for source in sources:
            line = f"- {source['title']}"
            if source.get("page") is not None:
                page = source["page"]
                pages = page if isinstance(page, (list, tuple)) else [page]
                page_text = ", ".join(str(x) for x in pages)
                line += f", {page_text}페이지"
            elif source.get("pages_total"):
                line += f" (총 {source['pages_total']}쪽; 개별 페이지 미기록)"
            else:
                line += " (개별 페이지 정보 미기록)"
            if source.get("url"):
                line += f"\n  URL: {source['url']}"
            lines.append(line)
        return "\n".join(lines)
