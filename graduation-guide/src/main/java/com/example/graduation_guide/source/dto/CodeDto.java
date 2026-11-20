package com.example.graduation_guide.source.dto;

import com.example.graduation_guide.curriculum.RequirementCode;
import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "항목 코드와 한글 명칭, 소속 그룹")
public record CodeDto(
        @Schema(description = "항목 코드", example = "DOUBLE_CORE") RequirementCode code,
        @Schema(description = "항목 한글 명칭", example = "복수전공 핵심") String label,
        @Schema(description = "소속 그룹", example = "DOUBLE") RequirementCode.Group group
) {
    public static CodeDto from(RequirementCode code) {
        return new CodeDto(code, code.label(), code.group());
    }
}
