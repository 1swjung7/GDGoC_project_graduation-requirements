package com.example.graduation_guide.chat.dto;

import io.swagger.v3.oas.annotations.media.Schema;

import java.util.List;

@Schema(description = "AI 챗봇 응답")
public record ChatResponse(
        @Schema(description = "AI가 생성한 답변") String answer,
        @Schema(description = "답변의 근거 출처 목록") List<ChatSourceDto> sources
) {
}
