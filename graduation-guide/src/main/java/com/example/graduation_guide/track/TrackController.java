package com.example.graduation_guide.track;

import com.example.graduation_guide.common.ApiResponse;
import com.example.graduation_guide.track.dto.TrackResponseDto;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@Tag(name = "이수 유형 조회", description = "학과별로 선택 가능한 전공심화·부전공·복수전공·교직이수 이수 유형과 그 요구 학점을 조회하는 API")
@RestController
public class TrackController {

    private final TrackService trackService;

    public TrackController(TrackService trackService) {
        this.trackService = trackService;
    }

    @Operation(summary = "선택 가능한 이수 유형 조회",
            description = "해당 학과에서 선택할 수 있는 이수 유형(전공심화/부전공/복수전공/교직이수)과 유형별 판정 항목·기준 학점을 반환합니다. " +
                    "선택 가능한 유형이 없으면 빈 배열을 반환합니다.")
    @GetMapping("/api/tracks")
    public ApiResponse<List<TrackResponseDto>> getTracks(
            @Parameter(description = "입학년도 (2021~2025)", example = "2023") @RequestParam int year,
            @Parameter(description = "단과대 이름", example = "지식서비스공과대학") @RequestParam String college,
            @Parameter(description = "학과 이름 (학과 구분이 없는 단과대는 생략)", example = "컴퓨터공학과")
            @RequestParam(required = false, defaultValue = "") String department
    ) {
        return ApiResponse.ok(trackService.getTracks(year, college, department));
    }
}
