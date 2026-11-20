package com.example.graduation_guide.chat.dto;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "AI 챗봇 질의 요청")
public record ChatRequest(
        @Schema(description = "질문 내용", example = "전공 심화를 못 채우면 졸업이 안 되나요?") String question,
        @Schema(description = "입학년도", example = "2023") Integer year,
        @Schema(description = "단과대", example = "지식서비스공과대학") String college,
        @Schema(description = "학과", example = "컴퓨터공학과") String department
) {
}
