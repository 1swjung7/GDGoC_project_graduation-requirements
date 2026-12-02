"""Condition-aware retriever for the Sungshin graduation RAG project.

This module combines:
1) deterministic lookups from structured_lookup.jsonl / the original JSON;
2) semantic evidence retrieval from the existing ChromaDB collection.

Run from the project root:
    .venv\\Scripts\\python.exe src\\retriever.py --query "2023학번 인문과학대학 졸업학점 기준은?"

For a fast structured-data-only check (does not need ChromaDB):
    .venv\\Scripts\\python.exe src\\retriever.py --query "..." --structured-only
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable

from query_parser import is_cpr_query, is_course_grade_query, is_registration_query, registration_types

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOOKUP_PATH = PROJECT_ROOT / "data" / "processed" / "structured_lookup.jsonl"
RAW_PATH_CANDIDATES = [
    PROJECT_ROOT / "data" / "raw" / "graduation_requirements_2021_2025.json",
    PROJECT_ROOT / "data" / "raw" / "성신여대_2021-2025학번_졸업요건_전공인정_통합_검증본.json",
]
CHUNKS_PATH = PROJECT_ROOT / "data" / "processed" / "rag_chunks.jsonl"
DB_PATH = PROJECT_ROOT / "vector_db"
COLLECTION_NAME = "sungshin_graduation_requirements"
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
SUPPORTED_COHORTS = {2021, 2022, 2023, 2024, 2025}


def norm(value: Any) -> str:
    """Normalize names for robust exact comparisons (spacing/punctuation-insensitive)."""
    if value is None:
        return ""
    value = unicodedata.normalize("NFKC", str(value)).casefold()
    return re.sub(r"[\s·․ㆍ\-–—_/()（）]+", "", value)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"JSONL 파일을 찾을 수 없습니다: {path}")
    rows = []
    with path.open("r", encoding="utf-8-sig") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path.name} {line_no}번째 줄 JSON 오류: {exc}") from exc
    return rows


def load_raw_json(project_root: Path) -> dict[str, Any]:
    candidates = [
        project_root / "data" / "raw" / p.name for p in RAW_PATH_CANDIDATES
    ]
    raw_dir = project_root / "data" / "raw"
    existing = next((p for p in candidates if p.exists()), None)
    if existing is None and raw_dir.exists():
        existing = next(iter(sorted(raw_dir.glob("*.json"))), None)
    if existing is None:
        raise FileNotFoundError(
            "원본 통합 JSON을 찾을 수 없습니다. data/raw/ 폴더에 "
            "graduation_requirements_2021_2025.json 파일이 있는지 확인하세요."
        )
    return json.loads(existing.read_text(encoding="utf-8-sig"))


def years_from_filter(filters: dict[str, Any]) -> set[int] | None:
    if filters.get("admission_year") is not None:
        return {int(filters["admission_year"])}
    value = filters.get("admission_year_range")
    if isinstance(value, list) and len(value) == 2:
        start, end = int(value[0]), int(value[1])
        return set(range(min(start, end), max(start, end) + 1))
    return None


def contains_name(values: Iterable[Any], target: str) -> bool:
    target_n = norm(target)
    return bool(target_n) and any(norm(v) == target_n for v in values if v not in (None, ""))


def source_ref(record: dict[str, Any], record_type: str = "") -> dict[str, Any]:
    """Extract source fields without inventing missing page numbers or URLs."""
    nested = record.get("source") if isinstance(record.get("source"), dict) else {}
    result: dict[str, Any] = {}
    source_id = record.get("source_id") or nested.get("source_id")
    document = nested.get("document") or record.get("source_guide") or record.get("source_title")
    page = nested.get("page") or record.get("source_page")
    url = record.get("source_url") or record.get("url") or nested.get("url")
    # Map only unambiguous, explicitly identified source references to the
    # registry. Do not infer page numbers from the source title.
    if not source_id and document and "졸업가이드" in str(document):
        source_id = "GRAD_GUIDE_2026_10"
    if not source_id and url and "17926/subview.do" in str(url):
        source_id = "CURRICULUM_FRAMEWORK"
    if source_id:
        result["source_id"] = source_id
    if document:
        result["document"] = document
    if page is not None:
        result["page"] = page
    if url:
        result["url"] = url
    if not result:
        result["source_status"] = "자료에 출처 상세정보가 별도로 기록되어 있지 않음"
    return result


class GraduationRetriever:
    def __init__(self, project_root: Path | None = None):
        self.root = project_root or PROJECT_ROOT
        # QueryParser is provided in the preceding development step.
        sys.path.insert(0, str(self.root / "src"))
        try:
            from query_parser import QueryParser
        except ImportError as exc:
            raise ImportError(
                "src/query_parser.py를 찾을 수 없습니다. Query Parser 추가 파일을 먼저 설치하세요."
            ) from exc
        self.parser = QueryParser(self.root)
        self.lookup_rows = read_jsonl(self.root / "data" / "processed" / "structured_lookup.jsonl")
        self.raw = load_raw_json(self.root)
        self._collection = None
        self._embedding_model = None

    def _match_admission_year(self, record: dict[str, Any], years: set[int] | None) -> bool:
        if years is None:
            return True
        try:
            return int(record.get("admission_year")) in years
        except (TypeError, ValueError):
            return False

    def _match_program(self, record: dict[str, Any], target: str | None, fields: tuple[str, ...] = ("program",)) -> bool:
        if not target:
            return True
        for field in fields:
            value = record.get(field)
            if isinstance(value, list) and contains_name(value, target):
                return True
            if isinstance(value, str) and norm(value) == norm(target):
                return True
        return False

    def _lookup_grad_credits(self, filters: dict[str, Any]) -> list[dict[str, Any]]:
        years = years_from_filter(filters)
        college = filters.get("college")
        program = filters.get("program")
        candidates: list[dict[str, Any]] = []
        for item in self.lookup_rows:
            if item.get("record_type") != "graduation_requirements_by_admission_year":
                continue
            r = item.get("record") or {}
            if not self._match_admission_year(r, years):
                continue
            r_college = r.get("college_name_normalized") or r.get("college_as_printed") or r.get("college_name_source_text")
            if college and norm(r_college) != norm(college):
                continue
            if program and norm(r.get("program_as_printed")) != norm(program):
                continue
            candidates.append(item)

        if program and not candidates:
            # A college-level row is not a program-level result. It is returned only
            # as a clearly-labelled broader fallback when the college is known.
            if college and any(norm(program) == norm(known) for known in self.parser.programs):
                for item in self.lookup_rows:
                    if item.get("record_type") != "graduation_requirements_by_admission_year":
                        continue
                    r = item.get("record") or {}
                    r_college = r.get("college_name_normalized") or r.get("college_as_printed") or r.get("college_name_source_text")
                    if self._match_admission_year(r, years) and norm(r_college) == norm(college) and r.get("scope") == "college_level_only":
                        clone = dict(item)
                        clone["retrieval_note"] = "요청한 학과의 개별 학점 행을 찾지 못해 단과대학 단위 자료를 참고자료로 반환함. 학과별 기준으로 단정하지 말 것."
                        candidates.append(clone)
        elif not program and college:
            # A college-only question should prefer college-level table rows.
            college_only = [x for x in candidates if (x.get("record") or {}).get("scope") == "college_level_only"]
            if college_only:
                candidates = college_only
        return candidates

    def _lookup_recognition(self, filters: dict[str, Any]) -> list[dict[str, Any]]:
        years = filters.get("academic_year")
        semester = filters.get("semester")
        code = filters.get("course_code")
        name = filters.get("course_name")
        department = filters.get("recognized_department")
        program = filters.get("program")
        college = filters.get("college")
        matches = []
        for item in self.lookup_rows:
            if item.get("record_type") != "major_recognition_courses":
                continue
            r = item.get("record") or {}
            if years is not None and int(r.get("academic_year") or -1) != int(years):
                continue
            if semester and r.get("semester") != semester:
                continue
            if code and str(r.get("course_code", "")).upper() != str(code).upper():
                continue
            if name and norm(r.get("course_name")) != norm(name):
                continue
            if department and norm(r.get("recognized_department")) != norm(department):
                continue
            receiving_name = str(r.get("recognized_department") or "")
            if program and norm(receiving_name.split()[-1] if receiving_name else "") != norm(program):
                continue
            if college and not norm(receiving_name).startswith(norm(college)):
                continue
            matches.append(item)
        return matches

    def _lookup_coverage_and_catalog(self, filters: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        years = years_from_filter(filters)
        program = filters.get("program")
        coverage, catalog = [], []
        for item in self.lookup_rows:
            r = item.get("record") or {}
            typ = item.get("record_type")
            if typ == "major_required_course_coverage_by_cohort":
                if self._match_admission_year(r, years) and self._match_program(r, program, ("program",)):
                    coverage.append(item)
            elif typ == "major_course_catalog_snapshots":
                if self._match_program(r, program, ("program",)):
                    catalog.append(item)
        return {"coverage": coverage, "catalog_snapshots": catalog}

    def _lookup_general_education(self, intent: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
        rules = self.raw.get("liberal_arts_general_rules") or {}
        years = years_from_filter(filters)
        out: list[dict[str, Any]] = []
        if intent == "common_general":
            candidates = rules.get("common_general_by_cohort", [])
            key = "common_general_by_cohort"
        elif intent == "core_general":
            candidates = rules.get("core_general_by_cohort", [])
            key = "core_general_by_cohort"
        else:
            candidates = rules.get("general_education_minimum_totals_by_cohort", [])
            key = "general_education_minimum_totals_by_cohort"
        for r in candidates:
            label = str(r.get("admission_years") or r.get("cohort") or "")
            nums = [int(x) for x in re.findall(r"20\d{2}", label)]
            applicable = True
            if years is not None and nums:
                lo, hi = min(nums), max(nums)
                applicable = any(lo <= y <= hi for y in years)
            if applicable:
                out.append({"record_type": key, "record": r, "source": {"document": "2026학년도 졸업가이드(2026.10)", "page": r.get("source_page", 36), "source_id": "GRAD_GUIDE_2026_10"}})
        if intent == "general_education":
            threshold = rules.get("course_pass_threshold")
            if threshold:
                out.append({"record_type": "course_pass_threshold", "record": threshold, "source": {"document": "2026학년도 졸업가이드(2026.10)", "page": threshold.get("source_page", 35), "source_id": "GRAD_GUIDE_2026_10"}})
        return out

    def _lookup_global_conditions(self, query: str) -> list[dict[str, Any]]:
        """Return only conditions clearly related to the query.

        The previous fallback returned every global condition when no keyword
        matched. That inflated result counts (for example, 18 records for a
        single question about total credits) and made it easier for unrelated
        evidence to leak into answer context.
        """
        q = norm(query)
        conditions = self.raw.get("global_graduation_conditions", []) or []
        if any(t in q for t in ["총학점만", "학점만", "영역별", "세부이수"]):
            # The dedicated required_category_credit_check record contains the
            # exact rule and is sufficient; avoid adding generic credit rules.
            ids = set()
        elif "총학점" in q:
            ids = {"total_credits", "category_minimums"}
        elif any(t in q for t in ["학기", "평점", "gpa"]):
            ids = set()
            if "학기" in q:
                ids.add("eight_semesters")
            if "평점" in q or "gpa" in q:
                ids.add("gpa")
        elif any(t in q for t in ["교양", "이수인정", "몇점"]):
            ids = {"general_education", "course_completion_grade"}
        elif "전공필수" in q or "핵심전공" in q:
            ids = {"major_requirements"}
        elif "논문" in q or "졸업시험" in q or "졸업고사" in q:
            ids = {"department_thesis_exam_performance"}
        elif any(t in q for t in ["졸업요건", "졸업조건", "졸업규정", "학사규정", "규정을설명"]):
            ids = {r.get("id") for r in conditions}
        else:
            # Unknown policy questions must not receive all unrelated rules.
            ids = set()

        result = [
            {"record_type": "global_graduation_conditions", "record": r, "source": source_ref(r)}
            for r in conditions if r.get("id") in ids
        ]
        if "학점만" in q or ("총학점" in q and "영역" in q):
            rule = self.raw.get("required_category_credit_check")
            if rule:
                result.append({
                    "record_type": "required_category_credit_check",
                    "record": rule,
                    "source": {
                        "document": "2026학년도 졸업가이드(2026.10)",
                        "page": rule.get("source_pages"),
                        "source_id": "GRAD_GUIDE_2026_10",
                    },
                })
        return result

    def _lookup_from_raw(self, parsed: dict[str, Any]) -> list[dict[str, Any]]:
        filters = parsed.get("filters", {})
        intent = parsed.get("intent")
        query = parsed.get("query", "")
        result: list[dict[str, Any]] = []

        if intent == "general_policy" and (is_registration_query(query) or is_cpr_query(query)):
            section = "graduation_registration_options" if is_registration_query(query) else "teacher_qualification_requirements"
            wanted_types = registration_types(query)
            base_document = (self.raw.get("metadata") or {}).get("base_document", "")
            for record in self.raw.get(section, []) or []:
                if section == "graduation_registration_options" and record.get("type") not in wanted_types:
                    continue
                if section == "teacher_qualification_requirements" and not is_cpr_query(record.get("rule", "")):
                    continue
                source = source_ref(record)
                # These sections explicitly inherit the dataset's base guide.
                if base_document and not source.get("document"):
                    source.update(source_ref({"source_title": base_document.removesuffix(".pdf")}))
                source["page"] = record.get("source_pages") or record.get("source_page")
                result.append({"record_type": section, "record": record, "source": source})
            return result

        if intent == "department_specific_general_education":
            program = filters.get("program")
            years = years_from_filter(filters)
            for r in self.raw.get("department_specific_required_general_education_courses", []) or []:
                applies = set(r.get("applies_to_admission_years") or [])
                if program and not contains_name(r.get("programs", []), program):
                    continue
                if years is not None and applies and not (years & applies):
                    continue
                result.append({"record_type": "department_specific_required_general_education_courses", "record": r, "source": {"document": "2026학년도 졸업가이드(2026.10)", "page": r.get("source_page"), "source_id": "GRAD_GUIDE_2026_10"}})

        elif intent in {"common_general", "core_general", "general_education"}:
            if intent != "general_education" or is_course_grade_query(query):
                result.extend(self._lookup_general_education(intent, filters))

        elif intent == "graduation_exam":
            program = filters.get("program")
            period = filters.get("notice_period")
            for r in self.raw.get("department_graduation_exam_rules", []) or []:
                if program and not contains_name(r.get("programs", []), program):
                    continue
                if period and norm(r.get("period")) != norm(period):
                    continue
                result.append({"record_type": "department_graduation_exam_rules", "record": r, "source": source_ref(r)})

        elif intent == "graduation_method":
            program = filters.get("program")
            for r in self.raw.get("graduation_method_by_program_2026_guide", []) or []:
                if program and norm(r.get("program")) != norm(program):
                    continue
                result.append({"record_type": "graduation_method_by_program_2026_guide", "record": r, "source": source_ref(r)})
            for r in self.raw.get("graduation_performance_and_required_courses", []) or []:
                if program and norm(r.get("program")) == norm(program):
                    result.append({"record_type": "graduation_performance_and_required_courses", "record": r, "source": source_ref(r)})

        elif intent == "interdisciplinary_major":
            track = filters.get("track_name")
            years = years_from_filter(filters)
            for r in self.raw.get("interdisciplinary_major_credit_requirements", []) or []:
                if track and norm(r.get("track_name")) != norm(track):
                    continue
                result.append({"record_type": "interdisciplinary_major_credit_requirements", "record": r, "source": {"document": "2026학년도 졸업가이드(2026.10)", "source_id": "GRAD_GUIDE_2026_10"}})

        elif intent == "general_policy":
            result.extend(self._lookup_global_conditions(query))
            # Add university-wide thesis/exam rules only when the question
            # explicitly asks about one of those topics. Never fall back to all.
            term_groups = [
                ("논문", "논문"), ("졸업시험", "졸업시험"), ("졸업고사", "졸업시험"),
                ("평점", "평점"), ("성적", "성적"), ("외국어", "외국어"),
                ("영어", "영어"), ("졸업인증", "인증"),
            ]
            wanted = {target for source, target in term_groups if source in query}
            if wanted:
                rule_matches = []
                for r in self.raw.get("university_wide_thesis_and_exam_rules", []) or []:
                    blob = norm(json.dumps(r, ensure_ascii=False))
                    if any(norm(term) in blob for term in wanted):
                        rule_matches.append(r)
                # Distinguish e.g. a thesis plan deadline from eligibility to
                # submit a thesis. Similar policy titles are not interchangeable.
                # Match the source's own topic words, not fixed policy values.
                scores = []
                for record in rule_matches:
                    terms = []
                    for token in re.findall(r"[가-힣A-Za-z]+", record.get("topic", "")):
                        for common in ("졸업", "논문", "제출", "필수", "이수", "기준"):
                            token = token.replace(common, "")
                        if len(token) >= 2 and token not in {"교과목", "과목", "방식"}:
                            terms.append(token)
                    scores.append(sum(len(term) for term in terms if norm(term) in norm(query)))
                best = max(scores, default=0)
                if best:
                    rule_matches = [record for record, score in zip(rule_matches, scores) if score == best]
                result.extend({"record_type": "university_wide_thesis_and_exam_rules", "record": r, "source": source_ref(r)} for r in rule_matches)

        elif intent == "major_required_courses":
            # Explain the difference only when the user actually asks whether
            # the two terms are equivalent. Keep only the two relevant definitions.
            if "핵심전공" in query and "전공필수" in query:
                for r in self.raw.get("major_completion_classification_rules", []) or []:
                    if r.get("term") in {"핵심전공", "전공필수"}:
                        result.append({
                            "record_type": "major_completion_classification_rules",
                            "record": r,
                            "source": source_ref(r),
                        })

        return result

    def _structured_lookup(self, parsed: dict[str, Any]) -> list[dict[str, Any]]:
        filters = parsed.get("filters", {})
        intent = parsed.get("intent")
        results: list[dict[str, Any]] = []
        if intent == "graduation_credit":
            results.extend(self._lookup_grad_credits(filters))
        elif intent == "major_recognition":
            results.extend(self._lookup_recognition(filters))
            # If historical year is not present, return the dataset coverage note separately.
            if filters.get("academic_year") is not None and int(filters["academic_year"]) not in (self.raw.get("major_recognition_coverage") or {}).get("available_years", []):
                results.append({"record_type": "major_recognition_coverage", "record": self.raw.get("major_recognition_coverage"), "retrieval_note": "요청한 수강 학년도 자료가 확보 범위에 없습니다."})
        elif intent == "major_required_courses":
            # Coverage and catalog records are only meaningful when a specific
            # cohort and program were supplied. Do not return the entire 136-row
            # coverage matrix for a conceptual question.
            years = years_from_filter(filters)
            program = filters.get("program")
            if years and program:
                matches = self._lookup_coverage_and_catalog(filters)
                results.extend(matches["coverage"])
                query = str(parsed.get("query") or "")
                asks_for_complete_list = any(term in query for term in ["전체", "전부", "모든 과목", "빠짐없이"])
                # If the user asks for the complete list but completeness is not
                # established, return the coverage warning only. A partial live
                # curriculum snapshot must not be mistaken for the full list.
                if not asks_for_complete_list:
                    results.extend(matches["catalog_snapshots"][:10])
        results.extend(self._lookup_from_raw(parsed))
        return results

    def _get_collection(self):
        if self._collection is not None:
            return self._collection
        if not (self.root / "vector_db").exists():
            return None
        try:
            import chromadb
            client = chromadb.PersistentClient(path=str(self.root / "vector_db"))
            self._collection = client.get_collection(COLLECTION_NAME, embedding_function=None)
            return self._collection
        except Exception:
            return None

    def _vector_search(self, query: str, filters: dict[str, Any], top_k: int) -> list[dict[str, Any]]:
        collection = self._get_collection()
        if collection is None or collection.count() == 0:
            return []
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            return []
        if self._embedding_model is None:
            manifest_path = self.root / "vector_db/build_manifest.json"
            embedding = json.loads(manifest_path.read_text(encoding="utf-8")).get("embedding", {}) if manifest_path.exists() else {}
            if embedding.get("model", EMBEDDING_MODEL) != EMBEDDING_MODEL:
                raise ValueError("벡터 DB 생성 모델과 검색 모델이 다릅니다.")
            self._embedding_model = SentenceTransformer(
                EMBEDDING_MODEL, device="cpu", revision=embedding.get("revision"),
            )
        emb = self._embedding_model.encode(
            [f"query: {query}"], convert_to_numpy=True, normalize_embeddings=True
        )[0].tolist()
        # Retrieve a wider candidate pool, then enforce metadata constraints in Python.
        # This avoids depending on exact formatting of pipe/comma-separated metadata.
        n = min(max(top_k * 12, 40), collection.count())
        # Registration options form a small, explicitly named policy group.
        # Exact policy terms should not be drowned out by hundreds of credit
        # table rows with broadly similar graduation vocabulary.
        query_options: dict[str, Any] = {}
        if is_registration_query(query):
            query_options["where"] = {"section": "graduation_registration_options"}
        response = collection.query(
            query_embeddings=[emb], n_results=n,
            include=["documents", "metadatas", "distances"],
            **query_options,
        )
        ids = (response.get("ids") or [[]])[0]
        docs = (response.get("documents") or [[]])[0]
        metas = (response.get("metadatas") or [[]])[0]
        dists = (response.get("distances") or [[]])[0]
        years = years_from_filter(filters)
        college = filters.get("college")
        program = filters.get("program")
        department = filters.get("recognized_department")
        out = []
        for cid, doc, meta, dist in zip(ids, docs, metas, dists):
            meta = meta or {}
            # Generic policy chunks have no cohort/college/program label; keep these as general support.
            row_year = meta.get("admission_year")
            if years is not None and row_year is not None:
                try:
                    if int(row_year) not in years:
                        continue
                except (TypeError, ValueError):
                    continue
            row_colleges = str(meta.get("colleges") or "")
            if college and row_colleges and norm(college) not in norm(row_colleges):
                continue
            row_programs = str(meta.get("programs") or "")
            if program and row_programs and norm(program) not in norm(row_programs):
                continue
            row_departments = str(meta.get("departments") or "")
            if department and row_departments and norm(department) not in norm(row_departments):
                continue
            out.append({
                "id": cid,
                "text": doc,
                "metadata": meta,
                "distance": float(dist) if dist is not None else None,
            })
            if len(out) >= top_k:
                break
        return out

    def retrieve(self, query: str, top_k: int = 5, structured_only: bool = False,
                 *, context: dict[str, Any] | None = None) -> dict[str, Any]:
        parsed = self.parser.parse(query, context=context)
        if parsed.get("context_conflicts"):
            return {
                "query": query, "parsed": parsed, "status": "needs_clarification",
                "missing_required": [], "notes": [],
                "structured_matches": [], "vector_evidence": [],
            }
        structured = self._structured_lookup(parsed)
        vector_evidence = [] if structured_only else self._vector_search(query, parsed.get("filters", {}), top_k)
        missing_required = list(parsed.get("missing_required") or [])
        status = "ok"
        notes = list(parsed.get("warnings") or [])

        # A department-specific education rule may explicitly apply to all covered cohorts.
        if parsed.get("intent") == "department_specific_general_education" and structured:
            applicable = set()
            for item in structured:
                rec = item.get("record") or {}
                applicable.update(rec.get("applies_to_admission_years") or [])
            if applicable and applicable.issuperset(SUPPORTED_COHORTS):
                missing_required = [x for x in missing_required if x != "admission_year"]
                notes.append("조회된 지정 교양 규칙은 데이터셋 범위의 2021~2025학번에 모두 적용된다고 기록되어 있습니다.")

        if not structured and not vector_evidence:
            status = "no_evidence"
        # Similar text cannot establish an exact course, cohort or exam match.
        # Keep vector results for diagnostics, but never use them as a substitute.
        exact_intents = {
            "graduation_credit", "major_recognition", "graduation_exam", "graduation_method",
            "department_specific_general_education", "common_general", "core_general",
            "major_required_courses", "interdisciplinary_major", "general_education",
        }
        if parsed.get("intent") in exact_intents and not structured:
            status = "no_evidence"
        if missing_required:
            status = "needs_clarification"
        cohort_intents = exact_intents - {"major_recognition", "graduation_exam", "graduation_method", "interdisciplinary_major"}
        requested_years = years_from_filter(parsed.get("filters", {}))
        if parsed.get("intent") in cohort_intents and requested_years and not requested_years.issubset(SUPPORTED_COHORTS):
            status = "scope_not_covered"
            notes.append("현재 지원 입학학번은 2021~2025학번입니다. 요청 범위의 일부에만 맞는 기준은 전체 범위에 적용하지 않습니다.")
        if parsed.get("intent") == "major_recognition":
            ay = parsed.get("filters", {}).get("academic_year")
            available = (self.raw.get("major_recognition_coverage") or {}).get("available_years", [])
            if ay is not None and ay not in available:
                status = "scope_not_covered"
        if parsed.get("intent") == "graduation_exam" and any(
            (x.get("record") or {}).get("status") == "not_found" for x in structured
        ):
            status = "source_not_found"
        if parsed.get("intent") == "major_required_courses":
            coverage = [x for x in structured if x.get("record_type") == "major_required_course_coverage_by_cohort"]
            if status != "scope_not_covered" and coverage and any((x.get("record") or {}).get("major_required_course_status") != "obtained" for x in coverage):
                status = "coverage_limited"

        return {
            "query": query,
            "parsed": parsed,
            "status": status,
            "missing_required": missing_required,
            "notes": notes,
            "structured_matches": structured,
            "vector_evidence": vector_evidence,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="사용자 조건을 적용해 졸업요건 구조화 데이터와 ChromaDB 근거를 검색합니다.")
    parser.add_argument("--query", required=True, help="사용자 질문")
    parser.add_argument("--top-k", type=int, default=5, help="벡터 근거 최대 개수")
    parser.add_argument("--structured-only", action="store_true", help="ChromaDB를 사용하지 않고 정확한 구조화 데이터만 조회")
    parser.add_argument("--json", action="store_true", help="전체 검색 결과를 JSON으로 출력")
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k는 1 이상이어야 합니다.")
    try:
        retriever = GraduationRetriever()
        result = retriever.retrieve(args.query, top_k=args.top_k, structured_only=args.structured_only)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
            return 0
        parsed = result["parsed"]
        print(f"질문: {args.query}")
        print(f"의도: {parsed.get('intent')}")
        print(f"검색 조건: {json.dumps(parsed.get('filters', {}), ensure_ascii=False)}")
        print(f"상태: {result['status']}")
        if result["missing_required"]:
            print("추가로 필요한 조건: " + ", ".join(result["missing_required"]))
        for note in result["notes"]:
            print("주의: " + note)
        print(f"\n구조화 데이터 검색 결과: {len(result['structured_matches'])}건")
        for i, item in enumerate(result["structured_matches"], 1):
            rec = item.get("record") or {}
            print("-" * 72)
            print(f"[{i}] {item.get('record_type')}")
            print(json.dumps(rec, ensure_ascii=False, indent=2, default=str)[:5000])
            if item.get("retrieval_note"):
                print("검색 주의사항: " + item["retrieval_note"])
            src = item.get("source") or source_ref(rec)
            if src:
                print("출처: " + json.dumps(src, ensure_ascii=False))
        print(f"\n벡터 검색 근거: {len(result['vector_evidence'])}건")
        for i, item in enumerate(result["vector_evidence"], 1):
            print("-" * 72)
            print(f"[{i}] {item['id']} | distance={item['distance']}")
            print(json.dumps(item["metadata"], ensure_ascii=False))
            print(item["text"][:1800])
        if not result["structured_matches"] and not result["vector_evidence"]:
            print("확인 가능한 근거를 찾지 못했습니다. 조건을 확인하거나 원본 자료를 보완해야 합니다.")
        return 0
    except Exception as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
