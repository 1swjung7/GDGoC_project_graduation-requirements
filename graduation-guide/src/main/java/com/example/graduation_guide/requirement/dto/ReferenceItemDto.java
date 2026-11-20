package com.example.graduation_guide.requirement.dto;

import com.example.graduation_guide.curriculum.RequirementCode;
import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "판정에는 쓰이지 않고 조회만 제공되는 참고용 항목")
public record ReferenceItemDto(
        @Schema(description = "항목 코드", example = "MAJOR_TOTAL") RequirementCode code,
        @Schema(description = "항목 한글 명칭", example = "전공 계") String label,
        @Schema(description = "학점", example = "48") int credits
) {
}
