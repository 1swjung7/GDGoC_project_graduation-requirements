package com.example.graduation_guide.requirement;

import com.example.graduation_guide.common.ApiResponse;
import com.example.graduation_guide.requirement.dto.CollegeDto;
import com.example.graduation_guide.requirement.dto.RequirementsResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@Tag(name = "졸업요건 조회", description = "입학년도·단과대·학과별 졸업요건을 조회하는 API")
@RestController
public class RequirementController {

    private final RequirementService requirementService;

    public RequirementController(RequirementService requirementService) {
        this.requirementService = requirementService;
    }

    @Operation(summary = "지원 입학년도 목록 조회", description = "졸업요건을 조회할 수 있는 입학년도 목록을 오름차순으로 반환합니다.")
    @GetMapping("/api/years")
    public ApiResponse<List<Integer>> getYears() {
        return ApiResponse.ok(requirementService.getYears());
    }

    @Operation(summary = "단과대 목록 조회",
            description = "해당 입학년도에 존재하는 단과대 목록을 CSV에 등장한 순서대로 반환합니다. " +
                    "hasDepartments는 그 단과대에 학과 구분이 있는지를 나타낸다.")
    @GetMapping("/api/colleges")
    public ApiResponse<List<CollegeDto>> getColleges(
            @Parameter(description = "입학년도 (2021~2025)", example = "2023") @RequestParam int year
    ) {
        return ApiResponse.ok(requirementService.getColleges(year));
    }

    @Operation(summary = "학과 목록 조회",
            description = "해당 입학년도·단과대의 학과 이름 목록을 반환합니다. 학과 구분이 없는 단과대는 빈 배열을 정상 응답으로 반환하고, " +
                    "존재하지 않는 단과대는 NOT_FOUND 오류를 반환합니다.")
    @GetMapping("/api/departments")
    public ApiResponse<List<String>> getDepartments(
            @Parameter(description = "입학년도 (2021~2025)", example = "2023") @RequestParam int year,
            @Parameter(description = "단과대 이름", example = "지식서비스공과대학") @RequestParam String college
    ) {
        return ApiResponse.ok(requirementService.getDepartments(year, college));
    }

    @Operation(summary = "졸업요건 조회",
            description = "해당 입학년도·단과대·학과의 졸업요건을 조회합니다. inputFields는 FE가 입력칸을 그릴 기본 판정 대상 항목이고, " +
                    "referenceItems는 판정에 쓰이지 않는 조회 전용 항목입니다(교직 등). " +
                    "전공심화·부전공·복수전공 항목은 여기 포함되지 않으며 /api/tracks에서 별도로 조회합니다.")
    @GetMapping("/api/requirements")
    public ApiResponse<RequirementsResponse> getRequirements(
            @Parameter(description = "입학년도 (2021~2025)", example = "2023") @RequestParam int year,
            @Parameter(description = "단과대 이름", example = "지식서비스공과대학") @RequestParam String college,
            @Parameter(description = "학과 이름 (학과 구분이 없는 단과대는 생략)", example = "컴퓨터공학과")
            @RequestParam(required = false, defaultValue = "") String department
    ) {
        return ApiResponse.ok(requirementService.getRequirements(year, college, department));
    }
}
