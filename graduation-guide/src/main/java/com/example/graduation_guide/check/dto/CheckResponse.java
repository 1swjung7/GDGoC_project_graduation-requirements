package com.example.graduation_guide.check.dto;

import com.example.graduation_guide.common.SourceDto;
import io.swagger.v3.oas.annotations.media.Schema;

import java.util.List;

@Schema(description = "졸업요건 판정 응답")
public record CheckResponse(
        @Schema(description = "판정에 반영된 이수 유형. 선택하지 않았으면 null", example = "DOUBLE") String track,
        @Schema(description = "판정 대상 항목별 결과 (기본 항목 다음에 이수 유형 항목 순서)") List<ItemResultDto> results,
        @Schema(description = "총 이수학점 판정 결과") TotalResultDto total,
        @Schema(description = "모든 항목과 총 학점을 모두 충족했는지 여부") boolean overallMet,
        @Schema(description = "근거 문서") SourceDto source,
        @Schema(description = "판정 방식 안내문") String notice
) {
}
