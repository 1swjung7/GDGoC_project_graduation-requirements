package com.example.graduation_guide.requirement.dto;

import com.example.graduation_guide.curriculum.RequirementCode;
import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "FE가 입력칸을 그리기 위한 판정 대상 항목")
public record InputFieldDto(
        @Schema(description = "항목 코드", example = "MAJOR_CORE") RequirementCode code,
        @Schema(description = "항목 한글 명칭", example = "전공 핵심") String label,
        @Schema(description = "이 항목의 기준 학점", example = "27") int required
) {
}
