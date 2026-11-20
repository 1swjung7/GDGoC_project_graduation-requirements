package com.example.graduation_guide.requirement.dto;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "단과대 정보")
public record CollegeDto(
        @Schema(description = "단과대 이름", example = "지식서비스공과대학") String name,
        @Schema(description = "학과 구분이 있는 단과대인지 여부", example = "true") boolean hasDepartments
) {
}
