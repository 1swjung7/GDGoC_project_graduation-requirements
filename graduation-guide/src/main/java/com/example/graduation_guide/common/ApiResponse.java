package com.example.graduation_guide.common;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "모든 API의 공통 응답 형식")
public record ApiResponse<T>(
        @Schema(description = "요청 처리 성공 여부") boolean success,
        @Schema(description = "성공 시 응답 데이터, 실패 시 null") T data,
        @Schema(description = "실패 시 오류 정보, 성공 시 null") ApiError error
) {

    public static <T> ApiResponse<T> ok(T data) {
        return new ApiResponse<>(true, data, null);
    }

    public static <T> ApiResponse<T> fail(String code, String message) {
        return new ApiResponse<>(false, null, new ApiError(code, message));
    }

    @Schema(description = "오류 코드와 메시지")
    public record ApiError(
            @Schema(description = "오류 코드", example = "NOT_FOUND") String code,
            @Schema(description = "오류 메시지") String message
    ) {
    }
}
