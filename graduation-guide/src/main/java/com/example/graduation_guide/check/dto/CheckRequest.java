package com.example.graduation_guide.check.dto;

import io.swagger.v3.oas.annotations.media.Schema;

import java.util.Map;

@Schema(description = "졸업요건 판정 요청")
public record CheckRequest(
        @Schema(description = "입학년도 (2021~2025)", example = "2023") Integer year,
        @Schema(description = "단과대 이름", example = "지식서비스공과대학") String college,
        @Schema(description = "학과 이름 (학과 구분이 없는 단과대는 생략 가능)", example = "컴퓨터공학과") String department,
        @Schema(description = "선택한 이수 유형. DEEP|MINOR|DOUBLE|NONE 중 하나이며, null/미전달/NONE이면 선택하지 않은 것으로 취급한다.",
                example = "DOUBLE")
        String track,
        @Schema(description = "항목별 이수 학점. 키는 RequirementCode 이름이며 해당 학과의 판정 대상(기본 리프 + 선택한 이수 유형의 리프)만 허용된다.",
                example = "{\"MAJOR_CORE\": 27, \"MAJOR_ADV\": 15}")
        Map<String, Integer> completed,
        @Schema(description = "총 이수 학점", example = "125") Integer totalCredits
) {
}
