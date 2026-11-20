package com.example.graduation_guide.track.dto;

import com.example.graduation_guide.curriculum.RequirementCode;
import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "이수 유형에 속한 판정 대상 항목")
public record TrackItemDto(
        @Schema(description = "항목 코드", example = "DOUBLE_CORE") RequirementCode code,
        @Schema(description = "항목 한글 명칭", example = "복수전공 핵심") String label,
        @Schema(description = "기준 학점", example = "27") int required
) {
}
