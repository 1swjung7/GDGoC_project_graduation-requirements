"""Evidence-grounded local RAG answer generator for the graduation chatbot.

Uses the existing GraduationRetriever + local Ollama model (Qwen3 0.6B).
High-precision fact types (credits, designated general education, recognition)
are rendered directly from structured JSON rather than delegated to the LLM.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from retriever import GraduationRetriever  # noqa: E402
from query_parser import is_cpr_query, is_registration_query, registration_types  # noqa: E402
from source_formatter import SourceFormatter  # noqa: E402

DEFAULT_MODEL = "qwen3:0.6b"
OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"

REQUIREMENT_LABELS = [
    ("general_common", "공통교양"),
    ("general_core", "핵심교양"),
    ("career_literacy", "진로소양"),
    ("general_total", "교양 총학점"),
    ("major_core", "전공핵심"),
    ("major_advanced", "전공심화"),
    ("major_total", "전공 총학점"),
    ("total_graduation", "졸업 총학점"),
]
OPTIONAL_LABELS = [
    ("major_enhancement_core", "전공심화 핵심"),
    ("major_enhancement_advanced", "전공심화 심화"),
    ("major_enhancement_total", "전공심화 총학점"),
    ("minor", "부전공"),
    ("double_major_core", "복수전공 핵심"),
    ("double_major_advanced", "복수전공 심화"),
    ("double_major_total", "복수전공 총학점"),
    ("teaching", "교직"),
]

MISSING_LABELS = {
    "admission_year": "입학학번(예: 2023학번)",
    "college_or_program": "단과대학 또는 학과/학부명",
    "program": "학과/학부명",
    "academic_year": "과목 개설 학년도",
    "semester": "학기(1학기 또는 2학기)",
    "course_code_or_name": "과목코드 또는 정확한 과목명",
    "recognized_department": "전공인정 여부를 확인할 학과명",
    "notice_period": "졸업시험 공지 학년도/학기",
    "admission_year_or_range": "입학학번 또는 학번 범위",
    "track_name": "연계전공/융합전공명",
}


def _present(value: Any) -> bool:
    return value not in (None, "", [], {})


def _record(item: dict[str, Any]) -> dict[str, Any]:
    value = item.get("record")
    return value if isinstance(value, dict) else {}


def render_credit_answer(item: dict[str, Any], query: str = "") -> str:
    record = _record(item)
    req = record.get("requirements") or {}
    year = record.get("admission_year")
    college = record.get("college_name_normalized") or record.get("college_as_printed") or "단과대학 미기록"
    program = record.get("program_as_printed")
    header = f"{year}학번 {college}"
    if program:
        header += f" {program}"
    lines = [header + "의 졸업학점 기준입니다."]
    cohort_label = record.get("source_cohort_label")
    cohort_note = record.get("cohort_mapping_note")
    if cohort_label:
        lines.append(f"※ 원문 졸업가이드의 적용 표기: {cohort_label}")
    elif cohort_note:
        lines.append(f"※ 학번 적용 참고: {cohort_note}")
    lines.extend(["", "[기본 이수학점]"])
    for key, label in REQUIREMENT_LABELS:
        value = req.get(key)
        if not _present(value):
            # A null/missing field must be disclosed when the user asked for it.
            if key == "major_total" and ("전공 총학점" in query or "전공학점" in query):
                lines.append("- 전공 총학점: 원본 자료에서 확인되지 않습니다. 전공핵심 학점과 전공 총학점은 동일한 값으로 간주하지 않았습니다.")
            continue
        text = str(value).strip()
        if key == "career_literacy":
            text = text.replace("(필수1)", "(필수 1학점)")
            if "학점" not in text:
                text += "학점"
            lines.append(f"- {label}: {text}")
        else:
            lines.append(f"- {label}: {text}학점")
    optional = [(label, req.get(key)) for key, label in OPTIONAL_LABELS if _present(req.get(key))]
    if optional:
        lines.extend(["", "[추가 이수 구분]"])
        for label, value in optional:
            lines.append(f"- {label}: {value}학점")
    if record.get("scope") == "college_level_only":
        lines.extend(["", "※ 이 자료는 단과대학 단위 기준입니다. 세부 학과별 기준으로 확대 해석하면 안 됩니다."])
    note = record.get("interpretation_note") or record.get("requirements_interpretation_note")
    if note:
        lines.append(f"※ 유의사항: {note}")
    return "\n".join(lines)


def render_general_education_answer(item: dict[str, Any]) -> str:
    record = _record(item)
    programs = record.get("programs") or []
    years = record.get("applies_to_admission_years") or []
    courses = record.get("mandatory_courses") or []
    if not courses:
        return "지정 교양 과목의 상세 목록이 자료에서 확인되지 않습니다."
    lines = ["자료에 기록된 학과별 지정 교양 기준입니다."]
    if programs:
        lines.append("적용 학과/학부: " + ", ".join(programs))
    if years:
        lines.append("적용 입학학번 범위: " + ", ".join(f"{y}학번" for y in years))
    lines.extend(["", "[지정 교양 과목]"])
    for course in courses:
        name = course.get("course_name") or "과목명 미기록"
        credit = course.get("credits")
        completion = course.get("completion_type")
        area = course.get("area")
        line = f"- {name}"
        if credit is not None:
            line += f": {credit}학점"
        if completion:
            line += f" ({completion})"
        if area:
            line += f", 영역: {area}"
        lines.append(line)
    listed_sum = record.get("listed_course_credit_sum")
    stated_total = record.get("stated_total_designated_credits", record.get("total_designated_credits"))
    if listed_sum is not None:
        lines.extend(["", f"목록에 기재된 과목 학점의 단순 합계: {listed_sum}학점"])
    if stated_total is not None:
        lines.append(f"원문 표의 지정 교양 총학점: {stated_total}학점")
    reconciliation = record.get("credit_reconciliation_status")
    if reconciliation:
        lines.append(f"학점 합계 검증 상태: {reconciliation}")
    lines.append("※ 이 규칙은 원본 자료의 적용 학번 범위 안에서만 해석해야 합니다.")
    return "\n".join(lines)


def render_recognition_answer(item: dict[str, Any]) -> str:
    record = _record(item)
    year = record.get("academic_year")
    semester = record.get("semester")
    code = record.get("course_code") or "과목코드 미기록"
    name = record.get("course_name") or "과목명 미기록"
    recognized = record.get("recognized_department") or "인정 학과 미기록"
    opening = record.get("opening_department")
    lines = [f"{year}학년도 {semester} 전공인정 조회 자료에서 해당 과목을 찾았습니다.", ""]
    lines.append(f"- 과목: {name} ({code})")
    if opening:
        lines.append(f"- 개설 학과: {opening}")
    lines.append(f"- 전공인정 학과: {recognized}")
    note = record.get("note")
    if note:
        lines.append(f"- 비고: {note}")
    scope_note = record.get("admission_cohort_scope_note")
    if scope_note:
        lines.append(f"※ 적용 범위: {scope_note}")
    return "\n".join(lines)


def _matches(retrieval: dict[str, Any], record_type: str) -> list[dict[str, Any]]:
    return [x for x in (retrieval.get("structured_matches") or []) if x.get("record_type") == record_type]


def render_general_rule(item: dict[str, Any], intent: str) -> str:
    record = _record(item)
    years = record.get("admission_years") or record.get("cohort") or "적용 학번 미기록"
    lines = [f"적용 학번: {years}"]
    if intent == "common_general":
        if record.get("credits_range"):
            lo, hi = record["credits_range"]
            lines.append(f"공통교양 이수 기준: {lo}~{hi}학점")
        elif record.get("credits_min_standard") is not None:
            lines.append(f"공통교양 이수 기준: {record['credits_min_standard']}학점 이상")
        elif record.get("rule"):
            lines.append(f"공통교양 이수 기준: {record['rule']}")
        if record.get("rule") and record.get("credits_range"):
            lines.append(record["rule"])
        if record.get("basic_required_courses"):
            lines.append("지정 과목: " + ", ".join(record["basic_required_courses"]))
        if record.get("english"):
            lines.append("영어 이수: " + str(record["english"]))
    else:
        if record.get("credits_min_standard") is not None:
            lines.append(f"핵심교양 기본 최소 이수학점: {record['credits_min_standard']}학점")
        if record.get("areas_min_standard") is not None:
            lines.append(f"핵심교양 기본 최소 영역 수: {record['areas_min_standard']}개 영역")
        if record.get("exceptions"):
            lines.append("예외 및 추가 조건: " + str(record["exceptions"]))
    return "\n".join(lines)


def render_global_policy_answer(retrieval: dict[str, Any]) -> str | None:
    query = ((retrieval.get("parsed") or {}).get("query") or retrieval.get("query") or "")
    check = next((x for x in _matches(retrieval, "required_category_credit_check")), None)
    if check and any(term in query for term in ["총학점만", "학점만", "영역별", "세부 이수"]):
        rec = _record(check)
        rule = rec.get("rule")
        if rule:
            lines = ["아니요. 졸업 총학점만 채운다고 졸업할 수 있는 것은 아닙니다.", str(rule)]
            portal = rec.get("check_in_portal")
            if portal:
                lines.append("확인 경로: " + str(portal))
            return "\n".join(lines)
    global_items = _matches(retrieval, "global_graduation_conditions")
    by_id = {_record(x).get("id"): _record(x) for x in global_items}
    if "학기" in query and ("평점" in query or "성적" in query) and by_id:
        return "정규 8학기 이상 이수해야 하며, 전 학년 성적평점평균은 2.0 이상이어야 합니다."
    return None


def render_registration_answer(retrieval: dict[str, Any]) -> str:
    query = (retrieval.get("parsed") or {}).get("query", "")
    items = _matches(retrieval, "graduation_registration_options")
    by_type = {_record(item).get("type"): _record(item) for item in items}
    lines = []
    for option in sorted(registration_types(query)):
        record = by_type.get(option)
        if record is None:
            lines.append(f"- {option}: 제공된 자료에서 확인되지 않습니다.")
            continue
        lines.append(f"- {option}: {record.get('course_registration') or '수강신청 기준은 자료에서 확인되지 않습니다.'}")
        for field, label in [("eligible_when", "신청 조건"), ("duration", "유예 기간"),
                             ("student_status", "학적 상태"), ("tuition", "등록금"), ("thesis", "논문·인증")]:
            if _present(record.get(field)):
                lines.append(f"  {label}: {record[field]}")
        if option == "학사학위취득 유예" and not _present(record.get("duration")):
            lines.append("  유예 기간: 제공된 자료에서 확인되지 않습니다.")
    return "\n".join(lines)


def render_exam_answer(item: dict[str, Any]) -> str:
    rec = _record(item)
    period = rec.get("period") or "공지 학기 미기록"
    if rec.get("status") == "not_found" or rec.get("eligible") == "official_notice_not_found":
        return f"{period} 졸업시험 공지는 확보된 자료에서 확인되지 않습니다. 다른 연도·학기의 합격 기준을 대신 적용하지 않았습니다."
    lines = [f"{period} 식품영양 관련 졸업시험 기준입니다."]
    eligible = rec.get("eligible")
    if eligible:
        lines.append("응시 대상: " + str(eligible))
    areas = rec.get("exam_areas") or []
    if areas:
        lines.append("시험 영역 및 문항 수:")
        for area in areas:
            lines.append(f"- {area.get('area')}: {area.get('questions')}문항")
    thresholds = rec.get("pass_thresholds") or {}
    total_min = thresholds.get("total_percent_min")
    each_min = thresholds.get("each_subject_or_area_percent_min")
    if total_min is not None:
        lines.append(f"합격 기준: 총점 {total_min}% 이상")
    if each_min is not None:
        lines.append(f"과목/세부 영역별 기준: 각각 {each_min}% 이상")
    if rec.get("retake_rule"):
        lines.append("재응시: " + str(rec["retake_rule"]))
    if rec.get("max_attempts_per_semester") is not None:
        lines.append(f"학기당 최대 응시 횟수: {rec['max_attempts_per_semester']}회")
    if rec.get("eligibility_change"):
        lines.append("응시 자격 변경: " + str(rec["eligibility_change"]))
    return "\n".join(lines)


def render_interdisciplinary_answer(item: dict[str, Any], filters: dict[str, Any]) -> str:
    rec = _record(item)
    years = filters.get("admission_year_range") or []
    label = None
    if years:
        label = f"{min(years)}~{max(years)}학번"
    major_map = rec.get("double_or_joint_major_minimum_credits") or {}
    minor_map = rec.get("joint_minor_minimum_credits") or {}
    def find_value(mapping: dict[str, Any]) -> Any:
        if label and label in mapping:
            return mapping[label]
        for k, v in mapping.items():
            digits = [int(x) for x in __import__('re').findall(r"20\d{2}", str(k))]
            if years and digits and min(years) >= min(digits) and max(years) <= max(digits):
                return v
        return None
    major_val = find_value(major_map)
    minor_val = find_value(minor_map)
    cohort_prefix = f"{min(years)}~{max(years)}학번 " if years else ""
    lines = [f"{cohort_prefix}{rec.get('track_name', '해당')} 연계전공 이수 기준입니다."]
    if major_val is not None:
        lines.append(f"복수전공/연계전공: {major_val}")
    if minor_val is not None:
        lines.append(f"연계부전공: {minor_val}")
    if major_val is None or minor_val is None:
        lines.append("요청한 학번 범위에 대한 일부 이수 기준은 자료에서 확인되지 않습니다.")
    return "\n".join(lines)


def _relevant_retrieval_for_sources(retrieval: dict[str, Any]) -> dict[str, Any]:
    """Drop noisy vector/source candidates when exact structured records exist."""
    parsed = retrieval.get("parsed") or {}
    intent = parsed.get("intent")
    matches = retrieval.get("structured_matches") or []
    query = parsed.get("query", "")
    allowed: set[str]
    if retrieval.get("status") in {"scope_not_covered", "source_not_found", "no_evidence"}:
        return {**retrieval, "structured_matches": [], "vector_evidence": []}
    mapping = {
        "graduation_credit": {"graduation_requirements_by_admission_year"},
        "department_specific_general_education": {"department_specific_required_general_education_courses"},
        "major_recognition": {"major_recognition_courses"},
        "graduation_exam": {"department_graduation_exam_rules"},
        "graduation_method": {"graduation_method_by_program_2026_guide"},
        "common_general": {"common_general_by_cohort"},
        "core_general": {"core_general_by_cohort"},
        "general_education": {"course_pass_threshold", "global_graduation_conditions"},
        "interdisciplinary_major": {"interdisciplinary_major_credit_requirements"},
    }
    if intent == "general_policy" and is_registration_query(query):
        allowed = {"graduation_registration_options"}
    elif intent == "general_policy" and is_cpr_query(query):
        allowed = {"teacher_qualification_requirements"}
    elif intent == "general_policy":
        if any(term in query for term in ["총학점만", "학점만", "영역별", "세부 이수"]):
            allowed = {"required_category_credit_check"}
        elif "평점" in query or "학기" in query:
            allowed = {"global_graduation_conditions"}
        else:
            allowed = {"global_graduation_conditions"}
    elif intent == "major_required_courses":
        allowed = {"major_completion_classification_rules"}
        if parsed.get("filters", {}).get("program"):
            allowed.add("major_required_course_coverage_by_cohort")
    else:
        allowed = mapping.get(intent, set())
    selected = [x for x in matches if x.get("record_type") in allowed]
    if is_registration_query(query):
        selected = [x for x in selected if _record(x).get("type") in registration_types(query)]
    elif is_cpr_query(query):
        selected = [x for x in selected if is_cpr_query(_record(x).get("rule", ""))]
    vector_evidence = retrieval.get("vector_evidence") or []
    if is_registration_query(query) or is_cpr_query(query):
        vector_evidence = [x for x in vector_evidence if (x.get("metadata") or {}).get("section") in allowed]
    # Exact structured evidence is the citation authority for these intents.
    return {**retrieval, "structured_matches": selected, "vector_evidence": [] if selected else vector_evidence}


def _structured_response(retrieval: dict[str, Any]) -> str | None:
    parsed = retrieval.get("parsed") or {}
    intent = parsed.get("intent")
    matches = retrieval.get("structured_matches") or []
    filters = parsed.get("filters") or {}
    query = parsed.get("query") or retrieval.get("query") or ""

    if intent == "graduation_credit":
        items = [x for x in matches if x.get("record_type") == "graduation_requirements_by_admission_year"]
        if len(items) == 1:
            return render_credit_answer(items[0], query=query)
        if len(items) > 1:
            return "조건에 맞는 졸업학점 기준이 여러 건 검색되어 하나로 확정할 수 없습니다. 학과 또는 단과대학 조건을 더 구체적으로 알려주세요."

    if intent == "department_specific_general_education":
        items = [x for x in matches if x.get("record_type") == "department_specific_required_general_education_courses"]
        if items:
            return render_general_education_answer(items[0])

    if intent in {"common_general", "core_general"}:
        target = "common_general_by_cohort" if intent == "common_general" else "core_general_by_cohort"
        items = [x for x in matches if x.get("record_type") == target]
        if len(items) == 1:
            return render_general_rule(items[0], intent)
        if len(items) > 1:
            return "적용 학번 범위에 해당하는 교양 규칙이 여러 건 검색되었습니다. 입학학번을 더 구체적으로 알려주세요."

    if intent == "general_policy":
        if is_registration_query(query):
            return render_registration_answer(retrieval)
        direct = render_global_policy_answer(retrieval)
        if direct:
            return direct

    if intent == "general_education":
        items = [x for x in matches if x.get("record_type") == "course_pass_threshold"]
        if items:
            rec = _record(items[0])
            return f"교양과목은 {rec.get('minimum_grade')} 이상(평점 {rec.get('grade_point')} 이상)이어야 이수로 인정됩니다."

    if intent == "major_recognition":
        items = [x for x in matches if x.get("record_type") == "major_recognition_courses"]
        if len(items) == 1:
            return render_recognition_answer(items[0])
        if len(items) > 1:
            return "조건에 맞는 전공인정 기록이 여러 건 검색되었습니다. 과목코드 또는 인정 학과를 더 구체적으로 알려주세요."
        if retrieval.get("status") == "scope_not_covered":
            return "현재 확보된 전공인정 자료는 2026학년도 1학기와 2학기 조회 결과입니다. 2023학년도 전공인정 과목 자료는 확보되지 않아 목록을 제공할 수 없습니다. 2026학년도 자료를 2023학년도 기준으로 대신 안내하지 않았습니다."

    if intent == "graduation_exam":
        items = [x for x in matches if x.get("record_type") == "department_graduation_exam_rules"]
        period = filters.get("notice_period")
        if period:
            items = [x for x in items if str(_record(x).get("period", "")).replace(" ", "") == str(period).replace(" ", "")]
        if len(items) == 1:
            return render_exam_answer(items[0])
        if len(items) > 1:
            return "요청한 학과와 학기에 해당하는 졸업시험 공지가 여러 건 검색되어 하나로 확정할 수 없습니다."
        if retrieval.get("status") == "source_not_found":
            return f"{period or '요청한 학년도/학기'} 졸업시험 공지는 확보된 자료에서 확인되지 않습니다. 다른 연도·학기의 합격 기준을 대신 적용하지 않았습니다."

    if intent == "major_required_courses":
        query_norm = query.replace(" ", "")
        if "핵심전공" in query_norm and "전공필수" in query_norm:
            items = [x for x in matches if x.get("record_type") == "major_completion_classification_rules"]
            core = next((_record(x) for x in items if _record(x).get("term") == "핵심전공"), None)
            required = next((_record(x) for x in items if _record(x).get("term") == "전공필수"), None)
            if core and required:
                return ("아니요. 핵심전공과 전공필수는 같은 의미가 아닙니다.\n"
                        "- 핵심전공: 전공 1·2영역의 교과목을 가리키는 영역 구분입니다. 모든 핵심전공 교과목이 개별 필수과목이라는 뜻은 아닙니다.\n"
                        f"- 전공필수: {required.get('definition')}를 뜻합니다.\n"
                        "따라서 핵심전공으로 분류된 모든 과목을 자동으로 전공필수라고 판단하면 안 됩니다.")
        coverage = [x for x in matches if x.get("record_type") == "major_required_course_coverage_by_cohort"]
        if coverage and any((_record(x).get("major_required_course_status") != "obtained") for x in coverage):
            detail = next((_record(x).get("detail") or _record(x).get("coverage_note") for x in coverage if (_record(x).get("detail") or _record(x).get("coverage_note"))), None)
            answer = "요청한 학과·학번의 전공필수 과목 전체 목록을 확보한 상태가 아닙니다. 핵심전공 학점 기준을 전공필수 과목 목록으로 간주하지 않았습니다."
            if detail:
                answer += "\n자료 범위: " + str(detail)
            answer += "\n정확한 전체 전공필수 목록은 해당 학과 사무실 또는 학과 교육과정 담당 부서에 추가 확인이 필요합니다."
            return answer

    if intent == "graduation_method":
        items = [x for x in matches if x.get("record_type") == "graduation_method_by_program_2026_guide"]
        if len(items) == 1:
            rec = _record(items[0])
            program = rec.get("program") or filters.get("program") or "요청한 전공"
            method = rec.get("method")
            if method:
                return (f"{program}의 졸업방식은 {method}입니다.\n"
                        f"적용 범위: {rec.get('source_scope', '자료에 기록된 적용 범위를 확인하세요.')}")
        if len(items) > 1:
            methods = {str(_record(x).get("method")) for x in items if _record(x).get("method")}
            if len(methods) == 1:
                rec = _record(items[0])
                return f"요청한 전공의 졸업방식은 {next(iter(methods))}입니다.\n적용 범위: {rec.get('source_scope', '')}"
            return "졸업방식 자료가 여러 건 검색되어 학과명을 더 구체적으로 확인해야 합니다."

    if intent == "interdisciplinary_major":
        items = [x for x in matches if x.get("record_type") == "interdisciplinary_major_credit_requirements"]
        if len(items) == 1:
            return render_interdisciplinary_answer(items[0], filters)
        if len(items) > 1:
            return "해당 연계전공의 이수학점 자료가 여러 건 검색되어 하나로 확정할 수 없습니다."

    return None

def _build_context(retrieval: dict[str, Any], max_chars: int = 14000) -> str:
    blocks: list[str] = []
    for item in retrieval.get("structured_matches") or []:
        block = {
            "record_type": item.get("record_type"),
            "record": _record(item),
            "retrieval_note": item.get("retrieval_note"),
            "source": item.get("source"),
        }
        blocks.append(json.dumps(block, ensure_ascii=False, default=str))
    for item in retrieval.get("vector_evidence") or []:
        block = {
            "text": item.get("text"),
            "metadata": item.get("metadata"),
            "distance": item.get("distance"),
        }
        blocks.append(json.dumps(block, ensure_ascii=False, default=str))
    context = "\n\n".join(blocks)
    return context[:max_chars]


def call_ollama(query: str, context: str, model: str = DEFAULT_MODEL, timeout: int = 180,
                *, ollama_url: str = OLLAMA_CHAT_URL) -> str:
    system_prompt = (
        "너는 성신여자대학교 졸업요건 안내 도우미다. 반드시 제공된 검색 근거만 사용해 한국어로 답한다.\n"
        "규칙: 1) 학점, 과목명, 연도, 학과, 인정 여부를 추측하거나 만들어내지 않는다. "
        "2) 근거가 질문의 학번·학과·학기와 다르면 사용하지 않는다. "
        "3) 단과대학 기준을 학과별 기준이라고 표현하지 않는다. "
        "4) 핵심전공을 전공필수와 동일시하지 않는다. "
        "5) 근거가 부족하면 확인되지 않는다고 답한다. "
        "6) 출처에 없는 페이지 번호를 만들지 않는다. 간결하고 정확하게 답한다."
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"[질문]\n{query}\n\n[근거]\n{context or '근거 없음'}"},
        ],
        "stream": False,
        "think": False,
        "options": {"temperature": 0.1, "num_ctx": 4096},
    }
    request = urllib.request.Request(
        ollama_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise TimeoutError("Ollama 응답 대기 시간이 초과되었습니다.") from exc
        raise ConnectionError(
            "Ollama에 연결하지 못했습니다. Ollama가 실행 중이고 'ollama list'에 qwen3:0.6b가 있는지 확인하세요. "
            f"상세 오류: {exc}"
        ) from exc
    text = str((data.get("message") or {}).get("content") or "").strip()
    if not text:
        raise RuntimeError("Ollama에서 빈 답변을 받았습니다.")
    return text


def build_answer(query: str, retrieval: dict[str, Any], source_formatter: SourceFormatter,
                 model: str = DEFAULT_MODEL, timeout: int = 180,
                 *, ollama_url: str = OLLAMA_CHAT_URL) -> dict[str, Any]:
    status = retrieval.get("status")
    missing = retrieval.get("missing_required") or []
    parsed = retrieval.get("parsed") or {}
    intent = parsed.get("intent")

    # Scope gaps take precedence over missing item-level filters when the requested year is unavailable.
    if parsed.get("context_conflicts"):
        fields = ", ".join(parsed["context_conflicts"])
        answer = f"질문에 적힌 조건과 별도로 전달된 사용자 정보의 {fields} 조건이 서로 다릅니다. 어느 조건으로 조회할지 확인해 주세요."
    elif status == "scope_not_covered" and intent == "major_recognition":
        requested_year = (parsed.get("filters") or {}).get("academic_year")
        requested_label = f"{requested_year}학년도 " if requested_year is not None else "요청한 학년도 "
        answer = (f"{requested_label}전공인정 자료는 확보되어 있지 않습니다. "
                  "현재 확보된 전공인정 자료는 2026학년도 1학기와 2학기 조회 결과뿐입니다. "
                  "2026학년도 자료를 요청한 과거 학년도의 기준으로 대신 안내하지 않았습니다.")
    elif status == "source_not_found":
        period = (parsed.get("filters") or {}).get("notice_period") or "요청한 학년도/학기"
        answer = f"{period} 졸업시험 공지는 확보된 자료에서 확인되지 않습니다. 다른 연도·학기의 합격 기준을 대신 적용하지 않았습니다."
    elif status == "needs_clarification" or missing:
        labels = [MISSING_LABELS.get(x, x) for x in missing]
        answer = "정확한 졸업요건을 확인하려면 추가 정보가 필요합니다. " + ", ".join(labels) + "을(를) 알려주세요."
    elif status in {"no_evidence"}:
        answer = "요청하신 조건에 해당하는 근거를 확보된 자료에서 확인하지 못했습니다. 다른 학번·학기·학과의 기준을 대신 적용하지 않았습니다."
    else:
        answer = _structured_response(_relevant_retrieval_for_sources(retrieval))
        if answer is None:
            context = _build_context(_relevant_retrieval_for_sources(retrieval))
            if not context.strip():
                answer = "제공된 자료에서 확인되지 않습니다."
            else:
                answer = call_ollama(query, context, model=model, timeout=timeout, ollama_url=ollama_url)

    # Cite only records relevant to the detected intent; never attach unrelated vector hits to a scoped answer.
    source_input = _relevant_retrieval_for_sources(retrieval)
    if status in {"scope_not_covered", "source_not_found", "no_evidence"}:
        source_input = {**retrieval, "structured_matches": [], "vector_evidence": []}
    sources = source_formatter.collect(source_input)

    return {
        "query": query,
        "status": status,
        "answer": answer,
        "sources": sources,
        "source_text": SourceFormatter.render(sources),
        "parsed": retrieval.get("parsed"),
        "retrieval_notes": retrieval.get("notes") or [],
        "structured_match_count": len(retrieval.get("structured_matches") or []),
        "vector_evidence_count": len(retrieval.get("vector_evidence") or []),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="성신여대 졸업요건 근거 기반 RAG 질의응답")
    parser.add_argument("--query", required=True, help="사용자 질문")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--structured-only", action="store_true", help="ChromaDB 벡터 검색을 생략하고 구조화 데이터만 사용")
    parser.add_argument("--json", action="store_true", help="답변 전체를 JSON으로 출력")
    args = parser.parse_args()

    retriever = GraduationRetriever(PROJECT_ROOT)
    formatter = SourceFormatter(PROJECT_ROOT)
    retrieval = retriever.retrieve(args.query, top_k=args.top_k, structured_only=args.structured_only)
    result = build_answer(args.query, retrieval, formatter, model=args.model, timeout=args.timeout)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        return 0

    parsed = result.get("parsed") or {}
    print(f"질문: {args.query}")
    print(f"의도: {parsed.get('intent')}")
    print("검색 조건: " + json.dumps(parsed.get("filters") or {}, ensure_ascii=False))
    print(f"검색 상태: {result['status']}")
    print(f"구조화 근거: {result['structured_match_count']}건 / 벡터 근거: {result['vector_evidence_count']}건")
    for note in result.get("retrieval_notes") or []:
        print("주의: " + str(note))
    print("\n" + "=" * 72)
    print("[답변]")
    print(result["answer"])
    print("\n" + result["source_text"])
    print("=" * 72)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"오류: {exc}", file=sys.stderr)
        raise SystemExit(1)
