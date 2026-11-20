package com.example.graduation_guide.common;

import com.example.graduation_guide.curriculum.SourceDocument;
import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "졸업요건 근거 문서 정보")
public record SourceDto(
        @Schema(description = "문서 제목") String title,
        @Schema(description = "근거 페이지 번호") Integer page,
        @Schema(description = "문서 URL") String url
) {
    public static SourceDto from(SourceDocument document) {
        if (document == null) {
            return null;
        }
        return new SourceDto(document.title(), document.page(), document.url());
    }
}
