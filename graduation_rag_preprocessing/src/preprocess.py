#!/usr/bin/env python3
"""Convert Sungshin graduation JSON into RAG text chunks + exact lookup records.

Uses only the Python standard library. Does not modify the source JSON.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

FIELD_LABELS = {
    "admission_year": "입학학번", "curriculum_year": "교육과정 연도",
    "same_row_shared_credits": "같은 행 공통 학점 여부", "major_enhancement_core": "전공심화 핵심",
    "major_enhancement_advanced": "전공심화 심화", "major_enhancement_total": "전공심화 총학점",
    "double_major_core": "복수전공 핵심", "double_major_advanced": "복수전공 심화",
    "special_major_track_requirements": "특수 전공트랙 요건",
    "college_name_source_text": "원문 단과대학 표기", "requirements_interpretation_note": "이수학점 해석 유의사항",
    "is_admission_cohort_specific": "입학학번별 교육과정 여부", "note_for_cohort_use": "학번별 적용 시 유의사항",
    "source_cohort_label": "원문 학번 표기", "academic_year_is_course_offering_year": "개설 학년도 기준 여부",
    "exam_areas": "시험 영역", "notice_year_specific_values": "공지 연도별 미확인 값",
    "catalog_record_count": "교육과정 레코드 수", "program_count": "학과/전공 수",
    "is_complete_for_all_departments": "전체 학과 확보 여부",
    "is_complete_for_all_cohorts_2021_2025": "2021~2025 모든 학번 확보 여부",
    "missing_historical_periods": "미확보 과거 기간", "unique_mappings": "중복 제거 후 매핑 수",
    "exact_duplicate_rows_removed": "제거한 완전 중복 행 수",
    "blank_recognized_department_count": "인정 학과 공란 수",
    "major_required_course_status": "전공필수 과목 목록 확보 상태",
    "college": "단과대학", "college_as_printed": "원문 표기 단과대학",
    "college_name_normalized": "정규화 단과대학명", "program": "학과/전공",
    "programs": "적용 학과/전공", "program_as_printed": "원문 표기 학과/전공",
    "requirements": "이수학점 기준", "requirements_numeric": "이수학점 숫자 기준",
    "requirements_qualifiers": "이수학점 세부 조건", "general_common": "공통교양",
    "general_core": "핵심교양", "career_literacy": "진로소양",
    "general_total": "교양 총학점", "major_core": "전공핵심",
    "major_advanced": "전공심화", "major_total": "전공 총학점",
    "total_graduation": "졸업 총학점", "minor": "부전공",
    "double_major_total": "복수전공 총학점", "teaching": "교직",
    "source": "출처", "document": "문서명", "page": "페이지",
    "source_page": "출처 페이지", "source_id": "출처 ID",
    "source_guide": "출처 졸업가이드", "source_url": "출처 URL",
    "source_cohort_label": "원문 학번 표기", "scope": "적용 범위",
    "interpretation_note": "해석상 유의사항", "note": "비고",
    "rule": "규칙", "definition": "정의", "important": "중요 사항",
    "condition": "졸업 조건", "mandatory": "필수 여부",
    "verification": "확인 방법", "requirement": "요구사항",
    "requirement_type": "요건 유형", "method": "졸업 방식",
    "status": "상태", "status_note": "상태 설명",
    "course_name": "과목명", "course_code": "과목코드",
    "credits": "학점", "semester": "학기", "academic_year": "개설 학년도",
    "catalog_year_or_snapshot": "교육과정 기준/스냅샷",
    "source_completion_type": "원문 이수구분", "mandatory_major_status": "전공필수 확정 여부",
    "recognized_department": "전공인정 학과", "opening_department": "개설 학과",
    "effective_from": "시행 시점", "abolition_date": "폐지일",
    "transition_rule": "경과 규정", "eligible": "응시 대상",
    "exam_areas": "시험 영역", "format": "시험 형식",
    "pass_rule": "합격 기준", "retake_rule": "재응시 규칙",
    "alternative_qualification": "대체 자격", "period": "공지 학년도/학기",
    "notice_period_is_not_admission_year": "공지 기간은 입학학번이 아님",
    "applicability_note": "적용 시 유의사항", "credits_range": "학점 범위",
    "admission_years": "적용 입학학번", "rule_group": "규칙 그룹",
    "mandatory_courses": "지정 필수 과목", "total_designated_credits": "지정 총학점",
    "listed_course_credit_sum": "나열 과목 학점 합계",
    "stated_total_designated_credits": "원문 표기 지정 총학점",
    "course_sum_matches_stated_total": "과목 학점 합계 일치 여부",
    "credit_reconciliation_status": "학점 검산 상태",
    "six_core_general_areas": "핵심교양 6개 영역",
    "course_pass_threshold": "과목 이수 기준",
    "common_general_by_cohort": "학번별 공통교양 기준",
    "core_general_by_cohort": "학번별 핵심교양 기준",
    "career_literacy_by_cohort": "학번별 진로소양 기준",
    "general_education_minimum_totals_by_cohort": "학번별 교양 최소학점",
    "details": "상세 내용", "area": "영역", "questions": "문항 수",
    "duration_minutes_by_period": "시험 시간(교시별 분)",
    "total_questions": "총 문항 수", "pass_thresholds": "합격 점수 기준",
    "each_subject_or_area_percent_min": "과목/영역별 최소 득점률",
    "type": "유형", "exceptions": "예외", "track_name": "전공 트랙",
    "double_or_joint_major_minimum_credits": "복수/공동전공 최소학점",
    "joint_minor_minimum_credits": "연계부전공 최소학점",
    "eligible_when": "신청 가능 조건", "student_status": "학적 상태",
    "course_registration": "수강신청", "tuition": "등록금", "thesis": "논문",
    "pages_used": "활용 페이지", "title": "자료명", "type": "자료 유형",
    "target_admission_years": "대상 입학학번", "details": "세부 내용",
    "applies_to_admission_years": "적용 입학학번", "source_scope": "출처 범위",
    "credit_table_scope": "학점표 적용 범위",
    "major_required_course_status": "전공필수 과목 목록 확보 상태",
    "detail": "상세 설명", "query_keys": "질의 시 필요한 키",
    "no_silent_defaults": "임의 기본값 사용 금지 사항",
    "minimum_student_inputs": "최소 학생 입력 정보",
    "additional_inputs_when_applicable": "추가 입력 정보",
    "required_lookup_order": "필수 조회 순서", "missing_data_policy": "자료 누락 시 처리",
}

SECTION_LABELS = {
    "graduation_requirements_by_admission_year": "학번별 졸업학점 기준",
    "liberal_arts_general_rules": "교양 이수 규칙",
    "department_specific_required_general_education_courses": "학과별 지정 교양 과목",
    "major_completion_classification_rules": "전공 이수구분 기준",
    "major_course_catalog_snapshots": "공개 교육과정 과목",
    "major_course_catalog_coverage": "공개 교육과정 자료 범위",
    "major_recognition_courses": "전공인정 과목",
    "major_recognition_coverage": "전공인정 자료 범위",
    "graduation_method_by_program_2026_guide": "학과별 졸업 방식",
    "graduation_performance_and_required_courses": "졸업 실기 및 필수 과목",
    "department_graduation_exam_rules": "학과별 졸업시험 규칙",
    "university_wide_thesis_and_exam_rules": "대학 공통 논문·시험 규칙",
    "certification_requirements_and_abolitions": "졸업인증 요건 및 폐지 사항",
    "global_graduation_conditions": "공통 졸업조건",
    "interdisciplinary_major_credit_requirements": "다전공 이수학점 기준",
    "interdisciplinary_major_rules": "다전공 이수 규칙",
    "teacher_qualification_requirements": "교직 이수 및 자격 요건",
    "graduation_registration_options": "졸업 관련 학적·등록 선택 사항",
    "required_category_credit_check": "이수구분별 학점 확인 규칙",
    "data_quality_and_gaps": "데이터 범위 및 미확보 사항",
    "general_education_policy_changes": "교양 제도 변경 사항",
    "graduation_exam_coverage": "졸업시험 자료 확보 범위",
    "graduation_method_fallback_rule": "졸업 방식 조회 시 대체 규칙",
    "major_required_course_coverage_by_cohort": "학번·학과별 전공필수 자료 확보 현황",
    "runtime_query_requirements": "실제 질의 시 필요한 학생 정보",
    "program_name_transition_notes": "학과명 변경 및 연결 규칙",
    "scope": "데이터 범위", "how_to_use": "데이터 사용 지침",
    "institution": "대학 정보",
    "sources_note": "자료 출처 및 범위 안내",
}

EXCLUDE_FROM_RAG = {"metadata", "validation_report", "sources", "major_recognition_courses",
                   "dataset_title", "schema_version", "generated_at"}
STRUCTURED_SECTIONS = {
    "graduation_requirements_by_admission_year",
    "major_course_catalog_snapshots",
    "major_recognition_courses",
    "major_required_course_coverage_by_cohort",
}


def label(key: str) -> str:
    return FIELD_LABELS.get(key, key.replace("_", " "))


def render_value(value: Any, indent: int = 0) -> str:
    """Render nested data without changing literal values or inferring missing data."""
    pad = "  " * indent
    if value is None:
        return ""
    if isinstance(value, bool):
        return "예" if value else "아니오"
    if isinstance(value, (str, int, float)):
        return str(value)
    if isinstance(value, list):
        if not value:
            return "없음(원본에 빈 목록으로 기록)"
        if all(not isinstance(x, (dict, list)) for x in value):
            return ", ".join(str(x) for x in value if x is not None)
        parts = []
        for item in value:
            rendered = render_value(item, indent + 1)
            if rendered:
                parts.append(f"{pad}- {rendered.replace(chr(10), chr(10) + pad + '  ')}")
        return "\n".join(parts)
    if isinstance(value, dict):
        parts = []
        for k, v in value.items():
            if v is None:
                continue
            rendered = render_value(v, indent + 1)
            if rendered == "":
                continue
            parts.append(f"{pad}{label(str(k))}: {rendered}")
        return "\n".join(parts)
    return str(value)


def walk_values(value: Any, wanted: set[str]) -> List[Any]:
    found: List[Any] = []
    if isinstance(value, dict):
        for k, v in value.items():
            if k in wanted and v is not None:
                found.append(v)
            found.extend(walk_values(v, wanted))
    elif isinstance(value, list):
        for v in value:
            found.extend(walk_values(v, wanted))
    return found


def first_value(value: Any, keys: Iterable[str]) -> Optional[Any]:
    values = walk_values(value, set(keys))
    return values[0] if values else None


def unique_flatten(values: List[Any]) -> List[Any]:
    result = []
    seen = set()
    for value in values:
        vals = value if isinstance(value, list) else [value]
        for v in vals:
            if v is None:
                continue
            marker = json.dumps(v, ensure_ascii=False, sort_keys=True, default=str)
            if marker not in seen:
                seen.add(marker)
                result.append(v)
    return result


GUIDE_REFERENCE_SECTIONS = {
    "teacher_qualification_requirements", "graduation_registration_options",
    "interdisciplinary_major_rules", "liberal_arts_general_rules",
    "certification_requirements_and_abolitions",
}


def make_metadata(section: str, record: Any, context: Dict[str, Any], source_index: Dict[str, dict],
                  base_source_id: str | None = None) -> dict:
    source_ids = unique_flatten(walk_values(record, {"source_id"}))
    source_urls = unique_flatten(walk_values(record, {"source_url", "url"}))
    pages = unique_flatten(walk_values(record, {"source_page", "source_pages", "page"}))
    inherited_source = False
    if (not source_ids and not source_urls and base_source_id
            and section.split(".", 1)[0] in GUIDE_REFERENCE_SECTIONS):
        # These guide reference sections inherit the dataset's explicitly named
        # base document. Never apply this to portal exports or department notices.
        source_ids = [base_source_id]
        inherited_source = True
    # Admission year is only populated from explicit admission_year fields or the
    # enclosing graduation_requirements_by_admission_year key. Notice periods and
    # academic offering years are never reinterpreted as admission cohorts.
    admission_year = context.get("admission_year")
    if admission_year is None:
        candidate = first_value(record, {"admission_year"})
        if candidate is not None:
            admission_year = candidate
    academic_year = first_value(record, {"academic_year"})
    notice_period = first_value(record, {"period"})
    programs = unique_flatten(walk_values(record, {"program", "programs"}))
    departments = unique_flatten(walk_values(record, {"department", "recognized_department", "opening_department"}))
    colleges = unique_flatten(walk_values(record, {"college", "college_as_printed", "college_name_normalized"}))
    course_codes = unique_flatten(walk_values(record, {"course_code"}))
    course_names = unique_flatten(walk_values(record, {"course_name"}))
    source_titles = []
    for sid in source_ids:
        src = source_index.get(str(sid))
        if src and src.get("title"):
            source_titles.append(src["title"])
    # ChromaDB metadata values should be simple scalars; keep multi-value
    # fields as delimited strings. The full original arrays remain in structured_data.
    section_label = (SECTION_LABELS.get(section, SECTION_LABELS.get(section.split(".", 1)[0], section) + " - " + label(section.split(".", 1)[1])) if "." in section else SECTION_LABELS.get(section, section))
    meta = {
        "section": section,
        "section_label": section_label,
        "record_type": "structured_record" if section in STRUCTURED_SECTIONS else "policy_or_reference",
        "source_ids": " | ".join(str(x) for x in source_ids),
        "source_titles": " | ".join(str(x) for x in source_titles),
        "source_urls": " | ".join(str(x) for x in source_urls),
        "source_pages": " | ".join(str(x) for x in pages),
        "programs": " | ".join(str(x) for x in programs),
        "departments": " | ".join(str(x) for x in departments),
        "colleges": " | ".join(str(x) for x in colleges),
        "course_codes": " | ".join(str(x) for x in course_codes),
        "course_names": " | ".join(str(x) for x in course_names),
    }
    if admission_year is not None:
        meta["admission_year"] = int(admission_year) if str(admission_year).isdigit() else admission_year
    if academic_year is not None:
        meta["academic_year"] = academic_year
        meta["academic_year_semantics"] = "course_offering_year_when_section_is_major_recognition_courses"
    if notice_period is not None:
        meta["notice_period"] = notice_period
    if context.get("cohort_label"):
        meta["source_cohort_label"] = context["cohort_label"]
    if inherited_source:
        meta["source_provenance"] = "dataset_base_document"
    return meta


def stable_id(section: str, index: int, record: Any, context: Dict[str, Any]) -> str:
    raw = json.dumps({"section": section, "index": index, "record": record, "context": context},
                     ensure_ascii=False, sort_keys=True, default=str)
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
    slug = re.sub(r"[^a-z0-9]+", "_", section.lower()).strip("_")[:28]
    return f"{slug}_{index:05d}_{digest}"


def make_chunk(section: str, index: int, record: Any, context: Dict[str, Any], source_index: Dict[str, dict],
               base_source_id: str | None = None) -> dict:
    head = SECTION_LABELS.get(section, section)
    extra_context = []
    if context.get("admission_year") is not None and not isinstance(record, dict) or (context.get("admission_year") is not None and isinstance(record, dict) and "admission_year" not in record):
        extra_context.append(f"입학학번: {context['admission_year']}학번")
    if context.get("cohort_label"):
        extra_context.append(f"원문 학번 구분: {context['cohort_label']}")
    body = render_value(record)
    text_parts = [f"자료 항목: {head}"]
    if extra_context:
        text_parts.extend(extra_context)
    if body:
        text_parts.append(body)
    text = "\n".join(text_parts).strip()
    meta = make_metadata(section, record, context, source_index, base_source_id)
    chunk = {
        "id": stable_id(section, index, record, context),
        "text": text,
        "metadata": meta,
        # Keep the original extracted object for traceability and exact-value checks.
        "structured_data": record,
    }
    return chunk


def iter_rag_records(data: dict):
    counters = Counter()
    for section, value in data.items():
        if section in EXCLUDE_FROM_RAG:
            continue
        if section == "graduation_requirements_by_admission_year":
            for year, year_obj in value.items():
                cohort_label = None
                for row in year_obj.get("total_credit_requirements_by_college_or_program", []):
                    cohort_label = row.get("source_cohort_label") or row.get("source", {}).get("cohort_label")
                    counters[section] += 1
                    yield section, counters[section], row, {"admission_year": year, "cohort_label": cohort_label}
            continue
        if isinstance(value, list):
            for item in value:
                counters[section] += 1
                yield section, counters[section], item, {}
            continue
        if isinstance(value, dict):
            # Split the liberal-arts rules one level further so each cohort rule is
            # independently retrievable; keep nested course lists with their rule.
            if section == "liberal_arts_general_rules":
                for subkey, subvalue in value.items():
                    sublabel = f"{section}.{subkey}"
                    if isinstance(subvalue, list) and subvalue and all(isinstance(x, dict) for x in subvalue):
                        for item in subvalue:
                            counters[sublabel] += 1
                            yield sublabel, counters[sublabel], item, {}
                    else:
                        counters[sublabel] += 1
                        yield sublabel, counters[sublabel], {subkey: subvalue}, {}
                continue
            counters[section] += 1
            yield section, counters[section], value, {}
            continue
        if isinstance(value, str) and value.strip():
            counters[section] += 1
            yield section, counters[section], value, {}


def iter_structured_records(data: dict):
    # Exact lookup datasets remain available as records; these must not be forced
    # through vector similarity for credit/course-recognition decisions.
    for section in ["graduation_requirements_by_admission_year", "major_course_catalog_snapshots",
                    "major_recognition_courses", "major_required_course_coverage_by_cohort"]:
        value = data.get(section)
        if section == "graduation_requirements_by_admission_year" and isinstance(value, dict):
            for year, year_obj in value.items():
                for idx, record in enumerate(year_obj.get("total_credit_requirements_by_college_or_program", []), 1):
                    yield section, record, {"admission_year": year, "row_index": idx}
        elif isinstance(value, list):
            for idx, record in enumerate(value, 1):
                ctx = {"row_index": idx}
                if section == "major_recognition_courses":
                    ctx["academic_year_semantics"] = "course_offering_year_not_admission_cohort"
                yield section, record, ctx


def main():
    parser = argparse.ArgumentParser(description="RAG preprocessing for graduation requirements JSON")
    parser.add_argument("--input", default="data/raw/성신여대_2021-2025학번_졸업요건_전공인정_통합_검증본.json")
    parser.add_argument("--output-dir", default="data/processed")
    args = parser.parse_args()
    input_path = Path(args.input)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not input_path.exists():
        raise SystemExit(f"입력 파일을 찾을 수 없습니다: {input_path}\n--input 경로를 확인하세요.")

    with input_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise SystemExit("최상위 JSON이 객체(dict)가 아닙니다.")

    source_index = {str(x.get("source_id")): x for x in data.get("sources", []) if x.get("source_id")}
    base_document = (data.get("metadata") or {}).get("base_document")
    base_ids = [source_id for source_id, source in source_index.items()
                if base_document and source.get("local_filename") == base_document]
    base_source_id = base_ids[0] if len(base_ids) == 1 else None
    chunks_path = output_dir / "rag_chunks.jsonl"
    structured_path = output_dir / "structured_lookup.jsonl"
    report_path = output_dir / "preprocessing_report.json"

    section_counts = Counter()
    chunk_ids = set()
    with chunks_path.open("w", encoding="utf-8") as f:
        for section, index, record, context in iter_rag_records(data):
            chunk = make_chunk(section, index, record, context, source_index, base_source_id)
            if chunk["id"] in chunk_ids:
                raise RuntimeError(f"중복 chunk id: {chunk['id']}")
            chunk_ids.add(chunk["id"])
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
            section_counts[section] += 1

    structured_counts = Counter()
    with structured_path.open("w", encoding="utf-8") as f:
        for section, record, context in iter_structured_records(data):
            item = {
                "record_id": stable_id(section, context.get("row_index", 0), record, context),
                "record_type": section,
                "lookup_context": context,
                "record": record,
            }
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
            structured_counts[section] += 1

    report = {
        "input_file": str(input_path),
        "dataset_title": data.get("dataset_title"),
        "scope_admission_years": data.get("scope", {}).get("admission_years"),
        "rag_chunk_count": sum(section_counts.values()),
        "rag_chunk_counts_by_section": dict(section_counts),
        "structured_lookup_count": sum(structured_counts.values()),
        "structured_lookup_counts_by_section": dict(structured_counts),
        "source_registry_count": len(source_index),
        "output_files": {
            "rag_chunks": str(chunks_path),
            "structured_lookup": str(structured_path),
        },
        "design_notes": [
            "원본 JSON은 변경하지 않음.",
            "벡터 검색용 텍스트와 원본 구조화 레코드를 분리함.",
            "3,915개 전공인정 기록은 정확한 학과·과목코드 조회를 위해 structured_lookup에 보존하고, 벡터 유사도만으로 인정 여부를 판정하지 않도록 RAG 청크에서는 제외함.",
            "academic_year는 전공인정 데이터에서 과목 개설 학년도이며 admission_year로 바꾸지 않음.",
            "졸업시험 공지 period는 공지 시점이며 admission_year로 추정하지 않음.",
            "null 필드는 원문에 없는 정보이므로 텍스트에 임의의 값을 생성하지 않음.",
            "출처 ID, 페이지, URL 및 structured_data 원본 레코드를 청크에 유지함.",
        ],
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
