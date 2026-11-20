package com.example.graduation_guide.check.dto;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "총 이수학점 판정 결과")
public record TotalResultDto(
        @Schema(description = "기준 총 학점", example = "130") int required,
        @Schema(description = "이수한 총 학점", example = "125") int completed,
        @Schema(description = "부족 학점", example = "5") int shortage,
        @Schema(description = "충족 여부") boolean met
) {
}
