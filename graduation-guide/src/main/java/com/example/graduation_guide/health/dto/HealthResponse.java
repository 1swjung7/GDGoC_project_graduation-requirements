package com.example.graduation_guide.health.dto;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "서버 상태 응답")
public record HealthResponse(
        @Schema(description = "서버 상태", example = "UP") String status
) {
}
