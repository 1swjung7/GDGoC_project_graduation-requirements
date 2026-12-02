"""Rule-based query parser for Sungshin graduation RAG.

This parser deliberately does NOT use an LLM for extracting hard filters.
It reads the project's structured_lookup.jsonl (and, optionally, the raw JSON)
so that cohort, college, program, course, semester and exam-period filters are
resolved deterministically.

Run from project root:
    .venv\\Scripts\\python.exe src\\query_parser.py --query "2023학번 인문과학대학 졸업학점은?"
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STRUCTURED_PATH = PROJECT_ROOT / "data" / "processed" / "structured_lookup.jsonl"
RAW_CANDIDATES = [
    PROJECT_ROOT / "data" / "raw" / "graduation_requirements_2021_2025.json",
    PROJECT_ROOT / "data" / "raw" / "성신여대_2021-2025학번_졸업요건_전공인정_통합_검증본.json",
]


def compact(value: Any) -> str:
    """Remove whitespace and common separators for Korean-name matching."""
    return re.sub(r"[\s·․ㆍ\-–—_/]+", "", str(value or "")).casefold()


def registration_types(query: str) -> set[str]:
    """Identify explicitly named registration options, including common aliases."""
    q = compact(query)
    types = set()
    if "학점등록" in q:
        types.add("학점등록")
    if any(term in q for term in ("논문인증등록", "논문등록", "인증등록")):
        types.add("논문·인증등록(수료생)")
    if any(term in q for term in ("학사학위취득유예", "학위취득유예", "졸업유예")):
        types.add("학사학위취득 유예")
    return types


def is_registration_query(query: str) -> bool:
    return bool(registration_types(query))


def is_cpr_query(query: str) -> bool:
    return "심폐소생술" in compact(query)


def is_course_grade_query(query: str) -> bool:
    q = compact(query)
    if any(term in q for term in ("재수강", "장학", "이의신청", "환불", "신청기간")):
        return False
    return any(term in q for term in ("몇점", "성적", "평점", "등급", "이수인정", "d-"))


def policy_sections(query: str) -> set[str]:
    """Only expose policy groups explicitly requested by the question."""
    q = compact(query)
    if is_registration_query(q):
        return {"graduation_registration_options"}
    if is_cpr_query(q):
        return {"teacher_qualification_requirements"}
    sections = set()
    if any(term in q for term in ("평점", "gpa", "학기", "총학점", "학점만", "영역별", "세부이수",
                                  "졸업요건", "졸업조건", "졸업규정", "학사규정", "규정을설명")):
        sections.add("global_graduation_conditions")
    if any(term in q for term in ("학점만", "영역별", "세부이수")):
        sections.add("required_category_credit_check")
    if any(term in q for term in ("논문", "졸업시험", "졸업고사", "외국어", "영어", "졸업인증")):
        sections.add("university_wide_thesis_and_exam_rules")
    return sections


def unique_keep_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if not value:
            continue
        key = compact(value)
        if key and key not in seen:
            seen.add(key)
            result.append(value)
    return result


class QueryParser:
    def __init__(self, project_root: Path | None = None):
        self.project_root = project_root or PROJECT_ROOT
        self.structured_path = self.project_root / "data" / "processed" / "structured_lookup.jsonl"
        self.raw_path = self._find_raw_json()
        self.rows = self._load_jsonl(self.structured_path)
        self.raw = self._load_raw_json(self.raw_path)
        self.colleges, self.programs, self.recognized_departments, self.course_names, self.tracks = self._build_vocab()
        self.program_college_by_year = self._build_program_college_map()

    def _find_raw_json(self) -> Path | None:
        for path in [
            self.project_root / "data" / "raw" / "graduation_requirements_2021_2025.json",
            self.project_root / "data" / "raw" / "성신여대_2021-2025학번_졸업요건_전공인정_통합_검증본.json",
        ]:
            if path.exists():
                return path
        raw_dir = self.project_root / "data" / "raw"
        if raw_dir.exists():
            candidates = sorted(raw_dir.glob("*.json"))
            if candidates:
                return candidates[0]
        return None

    @staticmethod
    def _load_jsonl(path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            raise FileNotFoundError(
                f"구조화 조회 파일이 없습니다: {path}\n"
                "프로젝트의 data/processed/structured_lookup.jsonl 위치를 확인하세요."
            )
        rows: list[dict[str, Any]] = []
        with path.open("r", encoding="utf-8-sig") as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"structured_lookup.jsonl {line_no}번째 줄 JSON 오류: {exc}") from exc
        return rows

    @staticmethod
    def _load_raw_json(path: Path | None) -> dict[str, Any]:
        if path is None:
            return {}
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            return {}

    def _build_vocab(self):
        colleges: list[str] = []
        programs: list[str] = []
        recognized_departments: list[str] = []
        course_names: list[str] = []
        tracks: list[str] = []

        for item in self.rows:
            record = item.get("record") or {}
            record_type = item.get("record_type")
            if record_type == "graduation_requirements_by_admission_year":
                colleges.extend([
                    record.get("college_name_normalized"),
                    record.get("college_as_printed"),
                    record.get("college_name_source_text"),
                ])
                programs.append(record.get("program_as_printed"))
            elif record_type == "major_required_course_coverage_by_cohort":
                colleges.append(record.get("college"))
                programs.append(record.get("program"))
            elif record_type == "major_course_catalog_snapshots":
                programs.append(record.get("program"))
                course_names.append(record.get("course_name"))
            elif record_type == "major_recognition_courses":
                # Keep receiving departments separate from academic programs.
                # e.g. "인문과학대학 국어국문학과" is not itself a program name.
                recognized_departments.append(record.get("recognized_department"))
                course_names.append(record.get("course_name"))

        # Supplement program, department and track names from the original JSON.
        for row in self.raw.get("department_specific_required_general_education_courses", []) or []:
            programs.extend(row.get("programs") or [])
        for row in self.raw.get("graduation_method_by_program_2026_guide", []) or []:
            programs.append(row.get("program"))
            colleges.append(row.get("college"))
        for row in self.raw.get("department_graduation_exam_rules", []) or []:
            programs.extend(row.get("programs") or [])
        for row in self.raw.get("interdisciplinary_major_credit_requirements", []) or []:
            tracks.append(row.get("track_name"))

        return (
            unique_keep_order(colleges),
            unique_keep_order(programs),
            unique_keep_order(recognized_departments),
            unique_keep_order(course_names),
            unique_keep_order(tracks),
        )

    def _build_program_college_map(self) -> dict[tuple[int, str], str]:
        mapping: dict[tuple[int, str], set[str]] = {}
        for item in self.rows:
            if item.get("record_type") != "graduation_requirements_by_admission_year":
                continue
            record = item.get("record") or {}
            program = record.get("program_as_printed")
            college = record.get("college_name_normalized") or record.get("college_as_printed")
            year = record.get("admission_year")
            if not program or not college:
                continue
            try:
                year_int = int(year)
            except (TypeError, ValueError):
                continue
            mapping.setdefault((year_int, compact(program)), set()).add(str(college))
        # Keep only unambiguous mappings for a particular cohort/program.
        result: dict[tuple[int, str], str] = {}
        for key, values in mapping.items():
            if len(values) == 1:
                result[key] = next(iter(values))
        return result

    @staticmethod
    def _find_longest_match(query: str, candidates: list[str]) -> str | None:
        normalized_query = compact(query)
        # Longest-first prevents a short name from matching inside a longer program name.
        for candidate in sorted(candidates, key=lambda x: len(compact(x)), reverse=True):
            candidate_norm = compact(candidate)
            if candidate_norm and candidate_norm in normalized_query:
                return candidate
        return None

    def parse(self, query: str, *, context: dict[str, Any] | None = None) -> dict[str, Any]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("질문을 입력해 주세요.")

        q = query.strip()
        filters: dict[str, Any] = {}
        warnings: list[str] = []

        # Admission year must be explicitly stated as a student cohort.
        range_patterns = [
            r"(20\d{2})\s*학번\s*(?:부터|~|∼|～|-)\s*(20\d{2})\s*학번(?:까지)?",
            r"(20\d{2})\s*[~～∼-]\s*(20\d{2})\s*학번",
        ]
        year_range = None
        for pattern in range_patterns:
            match = re.search(pattern, q)
            if match:
                year_range = [int(match.group(1)), int(match.group(2))]
                break
        if year_range:
            filters["admission_year_range"] = year_range
        else:
            year_matches = re.findall(r"(?<!\d)(20\d{2})\s*학번", q)
            if year_matches:
                filters["admission_year"] = int(year_matches[0])
                if len(set(year_matches)) > 1:
                    filters["admission_year_range"] = [int(year_matches[0]), int(year_matches[-1])]
                    filters.pop("admission_year", None)

        # Academic/course-offering year is separate from admission cohort.
        year_match = re.search(r"(?<!\d)(20\d{2})\s*학년도", q)
        if not year_match:
            year_match = re.search(r"(?<!\d)(20\d{2})\s*년", q)
        academic_year = int(year_match.group(1)) if year_match else None

        # Course offering year appears for course-recognition questions.
        if academic_year is not None and ("전공인정" in q or re.search(r"[A-Z]{2}\d{6}", q)):
            filters["academic_year"] = academic_year

        semester_match = re.search(r"([12])\s*학기", q)
        if semester_match:
            filters["semester"] = f"{semester_match.group(1)}학기"

        # Exact notice period (e.g. 2025학년도 2학기), not an admission year.
        if "졸업시험" in q or "졸업고사" in q:
            if academic_year is not None:
                if filters.get("semester"):
                    filters["notice_period"] = f"{academic_year}학년도 {filters['semester']}"
                else:
                    filters["notice_period"] = f"{academic_year}학년도"

        course_code_match = re.search(r"(?<![A-Za-z0-9])([A-Za-z]{2}\d{6})(?![A-Za-z0-9])", q)
        if course_code_match:
            filters["course_code"] = course_code_match.group(1).upper()

        college = self._find_longest_match(q, self.colleges)
        if college:
            filters["college"] = college

        program = self._find_longest_match(q, self.programs)
        # An unknown explicitly named department is still a hard constraint.
        # Dropping it would turn a department question into a college-only lookup.
        if not program:
            named_program = re.search(r"([가-힣A-Za-z0-9·]+(?:학과|학부))", q)
            if named_program:
                program = named_program.group(1)
        if program:
            # If a full recognized-department string is found, prefer it as the
            # recognized_department and keep the terminal department as program.
            filters["program"] = program

        recognized_department = self._find_longest_match(q, self.recognized_departments)
        if recognized_department:
            filters["recognized_department"] = recognized_department
            # Preserve a concise program name if the program itself was detected.
            terminal = recognized_department.split()[-1]
            if terminal and not filters.get("program"):
                filters["program"] = terminal

        course_name = self._find_longest_match(q, self.course_names)
        if course_name:
            filters["course_name"] = course_name

        track = self._find_longest_match(q, self.tracks)
        if track and ("연계전공" in q or "융합전공" in q):
            filters["track_name"] = track

        # HTTP callers send profile fields separately. Fill only absent filters;
        # never silently select between contradictory question/profile values.
        context = context or {}
        conflicts: list[str] = []
        year = context.get("year")
        if year is not None:
            explicit_year = filters.get("admission_year")
            explicit_range = filters.get("admission_year_range")
            if (explicit_year is not None and explicit_year != year) or (
                explicit_range is not None and explicit_range != [year, year]
            ):
                conflicts.append("입학년도")
            elif explicit_year is None and explicit_range is None:
                filters["admission_year"] = year
        for field, key, label in [
            ("college", "college", "단과대학"),
            ("department", "program", "학과"),
        ]:
            value = context.get(field)
            if value:
                if filters.get(key) and compact(filters[key]) != compact(value):
                    conflicts.append(label)
                elif not filters.get(key):
                    # Unknown names remain hard filters instead of disappearing.
                    filters[key] = value

        # Infer college only when cohort+program maps to exactly one official row.
        if not filters.get("college") and filters.get("admission_year") and filters.get("program"):
            inferred = self.program_college_by_year.get(
                (filters["admission_year"], compact(filters["program"]))
            )
            if inferred:
                filters["college"] = inferred
                warnings.append("단과대학은 해당 학번의 공식 졸업학점 표에서 학과에 대응하는 값으로 보완했습니다.")

        # Classify intent / record type.
        if is_registration_query(q) or is_cpr_query(q):
            intent = "general_policy"
            requirement_type = "general_policy"
        elif "전공인정" in q:
            intent = "major_recognition"
            requirement_type = "major_recognition"
        elif "졸업시험" in q or "졸업고사" in q:
            intent = "graduation_exam"
            requirement_type = "graduation_exam"
        elif "지정 교양" in q or "교양필수" in q or "지정교양" in q:
            intent = "department_specific_general_education"
            requirement_type = "department_specific_general_education"
        elif "공통교양" in q:
            intent = "common_general"
            requirement_type = "common_general"
        elif "핵심교양" in q:
            intent = "core_general"
            requirement_type = "core_general"
        elif "전공필수" in q:
            intent = "major_required_courses"
            requirement_type = "major_required_courses"
        elif "졸업방식" in q or "졸업방법" in q:
            intent = "graduation_method"
            requirement_type = "graduation_method"
        elif "연계전공" in q or "융합전공" in q:
            intent = "interdisciplinary_major"
            requirement_type = "interdisciplinary_major"
        elif any(term in q for term in ["졸업학점", "졸업 총학점", "전공 총학점", "교양 총학점", "부전공", "복수전공"]) or (
            "졸업" in q and "학점" in q and not any(term in q for term in ["학점만", "영역별", "세부 이수"])
        ):
            intent = "graduation_credit"
            requirement_type = "graduation_credit"
        elif "교양" in q:
            intent = "general_education"
            requirement_type = "general_education"
        else:
            intent = "general_policy"
            requirement_type = "general_policy"

        filters["requirement_type"] = requirement_type

        # Required information / safe clarification policy.
        missing_required: list[str] = []
        if intent == "graduation_credit":
            if "admission_year" not in filters and "admission_year_range" not in filters:
                missing_required.append("admission_year")
            if not filters.get("college") and not filters.get("program"):
                missing_required.append("college_or_program")
        elif intent == "department_specific_general_education":
            if "admission_year" not in filters and "admission_year_range" not in filters:
                missing_required.append("admission_year")
            if not filters.get("program"):
                missing_required.append("program")
        elif intent in {"common_general", "core_general"}:
            if "admission_year" not in filters and "admission_year_range" not in filters:
                missing_required.append("admission_year")
        elif intent == "major_recognition":
            if "academic_year" not in filters:
                missing_required.append("academic_year")
            if not filters.get("semester"):
                missing_required.append("semester")
            if not filters.get("course_code") and not filters.get("course_name"):
                missing_required.append("course_code_or_name")
            if not filters.get("recognized_department") and not filters.get("program"):
                missing_required.append("recognized_department")
        elif intent == "graduation_exam":
            if "notice_period" not in filters:
                missing_required.append("notice_period")
            if not filters.get("program"):
                missing_required.append("program")
        elif intent == "interdisciplinary_major":
            if "admission_year" not in filters and "admission_year_range" not in filters:
                missing_required.append("admission_year_or_range")
            if not filters.get("track_name"):
                missing_required.append("track_name")

        if missing_required:
            warnings.append("정확한 조회에 필요한 조건이 부족합니다: " + ", ".join(missing_required))

        return {
            "query": q,
            "filters": filters,
            "intent": intent,
            "missing_required": missing_required,
            "warnings": warnings,
            "needs_clarification": bool(missing_required or conflicts),
            "context_conflicts": conflicts,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="질문에서 졸업요건 검색 조건을 추출합니다.")
    parser.add_argument("--query", required=True, help="분석할 사용자 질문")
    args = parser.parse_args()
    try:
        result = QueryParser().parse(args.query)
    except Exception as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
