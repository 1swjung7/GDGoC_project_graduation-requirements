package com.example.graduation_guide.check;

import com.example.graduation_guide.check.dto.CheckRequest;
import com.example.graduation_guide.check.dto.CheckResponse;
import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import com.example.graduation_guide.curriculum.CsvCurriculumRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class CheckServiceTest {

    private CheckService service;

    @BeforeEach
    void setUp() {
        service = new CheckService(new CsvCurriculumRepository());
    }

    // 컴퓨터공학과 2023 기준: LIB_COMMON 15, LIB_CORE 15, LIB_CAREER 3, MAJOR_CORE 27, MAJOR_ADV 21, 총 130
    // 이수 유형: DEEP_CORE 12, DEEP_ADV 12 / MINOR 24 / DOUBLE_CORE 27, DOUBLE_ADV 18

    @Test
    void exactMatch_allMetAndOverallMet() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null,
                Map.of("LIB_COMMON", 15, "LIB_CORE", 15, "LIB_CAREER", 3, "MAJOR_CORE", 27, "MAJOR_ADV", 21),
                130);

        CheckResponse response = service.check(request);

        assertThat(response.overallMet()).isTrue();
        assertThat(response.results()).allMatch(r -> r.met() && r.shortage() == 0);
        assertThat(response.total().met()).isTrue();
    }

    @Test
    void zeroCompleted_allShortageEqualsRequired() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null, Map.of(), 0);

        CheckResponse response = service.check(request);

        assertThat(response.overallMet()).isFalse();
        assertThat(response.results()).allMatch(r -> !r.met());
        assertThat(response.results()).anyMatch(r -> r.code().name().equals("MAJOR_CORE") && r.shortage() == 27);
    }

    @Test
    void excessCredits_doNotCarryOverToOtherItems() {
        // LIB_COMMON 초과(20) 해도 MAJOR_ADV 부족은 그대로 남는다.
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null,
                Map.of("LIB_COMMON", 20, "LIB_CORE", 15, "LIB_CAREER", 3, "MAJOR_CORE", 27, "MAJOR_ADV", 10),
                100);

        CheckResponse response = service.check(request);

        var majorAdv = response.results().stream().filter(r -> r.code().name().equals("MAJOR_ADV")).findFirst().orElseThrow();
        assertThat(majorAdv.shortage()).isEqualTo(11);
        assertThat(response.overallMet()).isFalse();
    }

    @Test
    void missingItem_treatedAsZero() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null,
                Map.of("LIB_COMMON", 15, "LIB_CORE", 15), 130);

        CheckResponse response = service.check(request);

        var majorCore = response.results().stream().filter(r -> r.code().name().equals("MAJOR_CORE")).findFirst().orElseThrow();
        assertThat(majorCore.completed()).isZero();
        assertThat(majorCore.shortage()).isEqualTo(27);
    }

    @Test
    void itemsMetButTotalCreditsShort_overallMetFalse() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null,
                Map.of("LIB_COMMON", 15, "LIB_CORE", 15, "LIB_CAREER", 3, "MAJOR_CORE", 27, "MAJOR_ADV", 21),
                100);

        CheckResponse response = service.check(request);

        assertThat(response.results()).allMatch(r -> r.met());
        assertThat(response.total().met()).isFalse();
        assertThat(response.overallMet()).isFalse();
    }

    @Test
    void nonLeafCodeForIntegratedDepartment_isRejected() {
        CheckRequest request = new CheckRequest(2023, "간호대학", "간호학과", null, Map.of("MAJOR_CORE", 50), 130);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void negativeCompletedCredit_isRejected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null, Map.of("MAJOR_CORE", -5), 130);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void unknownCode_isRejected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null, Map.of("NOT_A_CODE", 5), 130);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void completedSumGreaterThanTotalCredits_isRejected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null, Map.of("MAJOR_CORE", 100), 50);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void outOfRangeYear2026_isRejectedAsInvalidYear() {
        CheckRequest request = new CheckRequest(2026, "지식서비스공과대학", "컴퓨터공학과", null, Map.of(), 100);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_YEAR);
    }

    @Test
    void negativeTotalCredits_isRejected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null, Map.of(), -1);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    // ---- 이수 유형(track) 관련 ----

    @Test
    void doubleTrackSelected_appendsDoubleItemsAfterBaseItems_andCountsTowardOverallMet() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", "DOUBLE",
                Map.of("LIB_COMMON", 15, "LIB_CORE", 15, "LIB_CAREER", 3, "MAJOR_CORE", 27, "MAJOR_ADV", 21,
                        "DOUBLE_CORE", 27, "DOUBLE_ADV", 18),
                130);

        CheckResponse response = service.check(request);

        assertThat(response.track()).isEqualTo("DOUBLE");
        assertThat(response.results()).extracting(r -> r.code().name())
                .containsExactly("LIB_COMMON", "LIB_CORE", "LIB_CAREER", "MAJOR_CORE", "MAJOR_ADV",
                        "DOUBLE_CORE", "DOUBLE_ADV");
        assertThat(response.overallMet()).isTrue();

        // DOUBLE 심화 부족분이 있으면 overallMet에 반영되어야 한다.
        CheckRequest shortRequest = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", "DOUBLE",
                Map.of("LIB_COMMON", 15, "LIB_CORE", 15, "LIB_CAREER", 3, "MAJOR_CORE", 27, "MAJOR_ADV", 21,
                        "DOUBLE_CORE", 27, "DOUBLE_ADV", 10),
                130);
        assertThat(service.check(shortRequest).overallMet()).isFalse();
    }

    @Test
    void noTrackSelected_noticeMentionsTracksNotReflected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", null, Map.of(), 0);

        CheckResponse response = service.check(request);

        assertThat(response.track()).isNull();
        assertThat(response.notice()).contains("전공심화·부전공·복수전공·교직이수 요건은 반영되지 않았습니다.");
    }

    @Test
    void trackSelected_noticeDoesNotMentionTracksNotReflected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", "DOUBLE", Map.of(), 0);

        CheckResponse response = service.check(request);

        assertThat(response.notice()).doesNotContain("전공심화·부전공·복수전공·교직이수 요건은 반영되지 않았습니다.");
    }

    @Test
    void teachingTrackSelected_appendsTeachingItemAfterBaseItems_andCountsTowardOverallMet() {
        // 인문과학대학 2023에는 TEACHING 트랙이 있다.
        CheckRequest request = new CheckRequest(2023, "인문과학대학", "", "TEACHING",
                Map.of("LIB_COMMON", 15, "LIB_CORE", 15, "LIB_CAREER", 3, "MAJOR_CORE", 27, "MAJOR_ADV", 21,
                        "TEACHING", 22),
                130);

        CheckResponse response = service.check(request);

        assertThat(response.track()).isEqualTo("TEACHING");
        assertThat(response.results()).extracting(r -> r.code().name())
                .containsExactly("LIB_COMMON", "LIB_CORE", "LIB_CAREER", "MAJOR_CORE", "MAJOR_ADV", "TEACHING");
        assertThat(response.overallMet()).isTrue();

        // TEACHING 부족분이 있으면 overallMet에 반영되어야 한다.
        CheckRequest shortRequest = new CheckRequest(2023, "인문과학대학", "", "TEACHING",
                Map.of("LIB_COMMON", 15, "LIB_CORE", 15, "LIB_CAREER", 3, "MAJOR_CORE", 27, "MAJOR_ADV", 21,
                        "TEACHING", 10),
                130);
        assertThat(service.check(shortRequest).overallMet()).isFalse();
    }

    @Test
    void trackNotAvailableForDepartment_isRejected() {
        // 사범대학 2023에는 MINOR 트랙이 없다.
        CheckRequest request = new CheckRequest(2023, "사범대학", "", "MINOR", Map.of(), 0);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void completedCodeFromUnselectedTrack_isRejected() {
        // track=DEEP인데 completed에 MINOR(다른 트랙) 코드를 보냄
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", "DEEP",
                Map.of("MINOR", 24), 130);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void anyTrackOnDepartmentWithNoTracks_isRejected() {
        // 간호대학 2023에는 이수 유형이 전혀 없다.
        CheckRequest request = new CheckRequest(2023, "간호대학", "간호학과", "DEEP", Map.of(), 130);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void completedSumWithTrackItems_greaterThanTotalCredits_isRejected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", "DOUBLE",
                Map.of("MAJOR_CORE", 27, "MAJOR_ADV", 21, "DOUBLE_CORE", 27, "DOUBLE_ADV", 18),
                50);

        assertThatThrownBy(() -> service.check(request))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void noneTrackLiteral_isTreatedAsNoTrackSelected() {
        CheckRequest request = new CheckRequest(2023, "지식서비스공과대학", "컴퓨터공학과", "NONE", Map.of(), 0);

        CheckResponse response = service.check(request);

        assertThat(response.track()).isNull();
    }
}
