package com.example.graduation_guide.check.dto;

import com.example.graduation_guide.curriculum.RequirementCode;
import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "판정 대상 항목별 결과")
public record ItemResultDto(
        @Schema(description = "항목 코드", example = "MAJOR_CORE") RequirementCode code,
        @Schema(description = "항목 한글 명칭", example = "전공 핵심") String label,
        @Schema(description = "기준 학점", example = "27") int required,
        @Schema(description = "이수 학점(입력하지 않으면 0)", example = "27") int completed,
        @Schema(description = "부족 학점 = max(0, 기준 - 이수)", example = "0") int shortage,
        @Schema(description = "충족 여부") boolean met
) {
}
