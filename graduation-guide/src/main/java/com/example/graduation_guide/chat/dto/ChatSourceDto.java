package com.example.graduation_guide.chat.dto;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "AI 답변의 근거 출처")
public record ChatSourceDto(
        @Schema(description = "문서 제목") String title,
        @Schema(description = "페이지 번호") Integer page,
        @Schema(description = "문서 URL") String url
) {
}
