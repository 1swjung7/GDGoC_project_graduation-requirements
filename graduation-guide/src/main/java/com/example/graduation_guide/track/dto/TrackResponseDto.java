package com.example.graduation_guide.track.dto;

import com.example.graduation_guide.curriculum.Track;
import io.swagger.v3.oas.annotations.media.Schema;

import java.util.List;

@Schema(description = "학과에서 선택 가능한 이수 유형 하나와 그 유형의 판정 항목")
public record TrackResponseDto(
        @Schema(description = "이수 유형 코드", example = "DOUBLE") Track track,
        @Schema(description = "이수 유형 한글 명칭", example = "복수전공") String label,
        @Schema(description = "이 유형의 판정 대상 항목 목록") List<TrackItemDto> items
) {
}
