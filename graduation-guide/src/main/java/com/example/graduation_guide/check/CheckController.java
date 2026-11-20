package com.example.graduation_guide.check;

import com.example.graduation_guide.check.dto.CheckRequest;
import com.example.graduation_guide.check.dto.CheckResponse;
import com.example.graduation_guide.common.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "졸업요건 판정", description = "입력한 이수 학점으로 졸업요건 항목별 충족 여부를 규칙 기반으로 판정하는 API")
@RestController
public class CheckController {

    private final CheckService checkService;

    public CheckController(CheckService checkService) {
        this.checkService = checkService;
    }

    @Operation(summary = "졸업요건 판정",
            description = "항목별 이수 학점과 총 이수 학점을 입력받아 기준 대비 충족 여부를 판정합니다. " +
                    "track으로 전공심화/부전공/복수전공 중 하나를 선택하면 기본 요건에 더해 해당 유형의 항목도 판정 대상에 포함됩니다. " +
                    "이수 내역은 저장하지 않고 요청 시 계산만 수행합니다. 초과 학점은 다른 항목으로 이월되지 않습니다.")
    @PostMapping("/api/graduation/check")
    public ApiResponse<CheckResponse> check(@RequestBody CheckRequest request) {
        return ApiResponse.ok(checkService.check(request));
    }
}
