package com.example.graduation_guide.source;

import com.example.graduation_guide.common.ApiResponse;
import com.example.graduation_guide.source.dto.CodeDto;
import com.example.graduation_guide.source.dto.SourceDocumentDto;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@Tag(name = "출처·코드 조회", description = "졸업요건의 근거 문서와 항목 코드 목록을 조회하는 API")
@RestController
public class SourceController {

    private final SourceService sourceService;

    public SourceController(SourceService sourceService) {
        this.sourceService = sourceService;
    }

    @Operation(summary = "근거 문서 조회", description = "해당 입학년도에 적용되는 졸업요건 근거 문서 목록을 반환합니다.")
    @GetMapping("/api/sources")
    public ApiResponse<List<SourceDocumentDto>> getSources(
            @Parameter(description = "입학년도 (2021~2025)", example = "2023") @RequestParam int year
    ) {
        return ApiResponse.ok(sourceService.getSources(year));
    }

    @Operation(summary = "항목 코드 목록 조회", description = "졸업요건 항목 코드(RequirementCode) 전체와 한글 명칭·소속 그룹을 반환합니다.")
    @GetMapping("/api/codes")
    public ApiResponse<List<CodeDto>> getCodes() {
        return ApiResponse.ok(sourceService.getCodes());
    }
}
