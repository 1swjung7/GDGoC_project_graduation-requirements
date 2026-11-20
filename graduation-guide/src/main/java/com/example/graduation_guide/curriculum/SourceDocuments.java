package com.example.graduation_guide.curriculum;

import java.util.List;

/**
 * 졸업요건 근거 문서(연도별 교육과정 편성표) 메타데이터. source_documents.csv 파일 없이,
 * curriculum.csv의 doc_key가 어떤 입학년도 구간을 가리키는지를 코드에 직접 정의한다.
 * title/page/url은 아직 확정되지 않아 임시 값이며, 확정되면 이 목록만 수정하면 된다.
 */
public final class SourceDocuments {

    public static final List<SourceDocument> ALL = List.of(
            new SourceDocument("D2021", "2021학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)", 2021, 2022, null, ""),
            new SourceDocument("D2023", "2023학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)", 2023, 2023, null, ""),
            new SourceDocument("D2024", "2024학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)", 2024, 2024, null, ""),
            new SourceDocument("D2025", "2025학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)", 2025, 2025, null, "")
    );

    private SourceDocuments() {
    }
}
