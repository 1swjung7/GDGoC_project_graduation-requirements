package com.example.graduation_guide.source.dto;

import com.example.graduation_guide.curriculum.SourceDocument;
import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "졸업요건 근거 문서 정보")
public record SourceDocumentDto(
        @Schema(description = "문서 제목") String title,
        @Schema(description = "이 문서가 적용되는 입학년도 시작", example = "2021") int yearFrom,
        @Schema(description = "이 문서가 적용되는 입학년도 끝", example = "2022") int yearTo,
        @Schema(description = "근거 페이지 번호") Integer page,
        @Schema(description = "문서 URL") String url
) {
    public static SourceDocumentDto from(SourceDocument document) {
        return new SourceDocumentDto(document.title(), document.yearFrom(), document.yearTo(),
                document.page(), document.url());
    }
}
