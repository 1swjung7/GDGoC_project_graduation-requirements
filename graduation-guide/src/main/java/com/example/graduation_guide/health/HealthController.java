package com.example.graduation_guide.health;

import com.example.graduation_guide.common.ApiResponse;
import com.example.graduation_guide.health.dto.HealthResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "서버 상태", description = "서버가 정상 동작 중인지 확인하는 API")
@RestController
public class HealthController {

    @Operation(summary = "서버 상태 확인", description = "서버가 요청을 처리할 수 있는 상태인지 확인합니다.")
    @GetMapping("/api/health")
    public ApiResponse<HealthResponse> health() {
        return ApiResponse.ok(new HealthResponse("UP"));
    }
}
