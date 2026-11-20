package com.example.graduation_guide.requirement.dto;

import com.example.graduation_guide.common.SourceDto;
import io.swagger.v3.oas.annotations.media.Schema;

import java.util.List;

@Schema(description = "입학년도·단과대·학과별 졸업요건 조회 응답")
public record RequirementsResponse(
        @Schema(description = "입학년도", example = "2023") int year,
        @Schema(description = "단과대", example = "지식서비스공과대학") String college,
        @Schema(description = "학과 (단과대 단위 요건이면 빈 문자열)", example = "컴퓨터공학과") String department,
        @Schema(description = "총 졸업 이수학점", example = "130") int totalCredits,
        @Schema(description = "판정 대상 입력 항목 목록") List<InputFieldDto> inputFields,
        @Schema(description = "조회 전용(판정 제외) 참고 항목 목록") List<ReferenceItemDto> referenceItems,
        @Schema(description = "비고") String notes,
        @Schema(description = "근거 문서") SourceDto source
) {
}
