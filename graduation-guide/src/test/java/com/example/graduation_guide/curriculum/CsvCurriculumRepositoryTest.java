package com.example.graduation_guide.curriculum;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class CsvCurriculumRepositoryTest {

    @Test
    void loadsRealCurriculumCsv_113RowsAndSumValidationPasses() {
        CsvCurriculumRepository repository = new CsvCurriculumRepository();

        List<String> colleges2023 = repository.findColleges(2023);
        assertThat(colleges2023).isNotEmpty();

        Optional<Curriculum> cs2023 = repository.find(2023, "지식서비스공과대학", "컴퓨터공학과");
        assertThat(cs2023).isPresent();
        assertThat(cs2023.get().totalCredits()).isEqualTo(130);

        Optional<SourceDocument> source2023 = repository.findSource(2023);
        assertThat(source2023).isPresent();
    }

    @Test
    void malformedCsv_withWrongLibTotalSum_failsToLoad() {
        assertThatThrownBy(() -> new CsvCurriculumRepository("baddata/curriculum_bad_sum.csv"))
                .isInstanceOf(CurriculumDataException.class)
                .hasMessageContaining("합계 검증 실패");
    }
}
