package com.example.graduation_guide.source;

import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import com.example.graduation_guide.curriculum.CsvCurriculumRepository;
import com.example.graduation_guide.curriculum.RequirementCode;
import com.example.graduation_guide.source.dto.CodeDto;
import com.example.graduation_guide.source.dto.SourceDocumentDto;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class SourceServiceTest {

    private SourceService service;

    @BeforeEach
    void setUp() {
        service = new SourceService(new CsvCurriculumRepository());
    }

    @Test
    void getSources_2022_returnsDocumentCovering2021To2022() {
        List<SourceDocumentDto> sources = service.getSources(2022);

        assertThat(sources).hasSize(1);
        assertThat(sources.get(0).yearFrom()).isEqualTo(2021);
        assertThat(sources.get(0).yearTo()).isEqualTo(2022);
    }

    @Test
    void getSources_outOfRangeYear_throwsInvalidYear() {
        assertThatThrownBy(() -> service.getSources(2026))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_YEAR);
    }

    @Test
    void getCodes_containsAllRequirementCodesWithGroups() {
        List<CodeDto> codes = service.getCodes();

        assertThat(codes).hasSize(RequirementCode.values().length);
        assertThat(codes).filteredOn(c -> c.code() == RequirementCode.DOUBLE_CORE)
                .singleElement()
                .extracting(CodeDto::group).isEqualTo(RequirementCode.Group.DOUBLE);
        assertThat(codes).filteredOn(c -> c.code() == RequirementCode.LIB_COMMON)
                .singleElement()
                .extracting(CodeDto::group).isEqualTo(RequirementCode.Group.LIB);
    }
}
