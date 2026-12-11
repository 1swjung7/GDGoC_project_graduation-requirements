package com.example.graduation_guide.curriculum;

import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static com.example.graduation_guide.curriculum.RequirementCode.*;
import static org.assertj.core.api.Assertions.assertThat;

class CurriculumLeafResolverTest {

    private Curriculum curriculum(Map<RequirementCode, Integer> credits) {
        return new Curriculum("D2023", "테스트대학", "테스트학과", 130, credits, "");
    }

    @Test
    void splitDepartment_hasCoreAndAdvAsLeaves_andTotalAsReference() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(LIB_COMMON, 15);
        credits.put(LIB_CORE, 15);
        credits.put(LIB_CAREER, 3);
        credits.put(LIB_TOTAL, 33);
        credits.put(MAJOR_CORE, 27);
        credits.put(MAJOR_ADV, 21);
        credits.put(MAJOR_TOTAL, 48);

        ResolvedRequirements resolved = CurriculumLeafResolver.resolveLeaves(curriculum(credits));

        assertThat(resolved.leaves()).containsExactly(LIB_COMMON, LIB_CORE, LIB_CAREER, MAJOR_CORE, MAJOR_ADV);
        assertThat(resolved.referenceItems()).containsExactly(LIB_TOTAL, MAJOR_TOTAL);
    }

    @Test
    void integratedMajorDepartment_hasMajorTotalAsLeaf_notReference() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(LIB_COMMON, 15);
        credits.put(LIB_CORE, 9);
        credits.put(LIB_CAREER, 1);
        credits.put(LIB_TOTAL, 25);
        credits.put(MAJOR_TOTAL, 102);

        ResolvedRequirements resolved = CurriculumLeafResolver.resolveLeaves(curriculum(credits));

        assertThat(resolved.leaves()).containsExactly(LIB_COMMON, LIB_CORE, LIB_CAREER, MAJOR_TOTAL);
        assertThat(resolved.referenceItems()).containsExactly(LIB_TOTAL);
    }

    @Test
    void noLibDetail_libTotalAndMajorTotalAreLeaves() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(LIB_TOTAL, 30);
        credits.put(MAJOR_TOTAL, 63);

        ResolvedRequirements resolved = CurriculumLeafResolver.resolveLeaves(curriculum(credits));

        assertThat(resolved.leaves()).containsExactly(LIB_TOTAL, MAJOR_TOTAL);
        assertThat(resolved.referenceItems()).isEmpty();
    }

    @Test
    void noCareerColumn_libLeavesAreCommonAndCoreOnly() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(LIB_COMMON, 12);
        credits.put(LIB_CORE, 15);
        credits.put(LIB_TOTAL, 27);
        credits.put(MAJOR_CORE, 29);
        credits.put(MAJOR_ADV, 21);
        credits.put(MAJOR_TOTAL, 50);

        ResolvedRequirements resolved = CurriculumLeafResolver.resolveLeaves(curriculum(credits));

        assertThat(resolved.leaves()).containsExactly(LIB_COMMON, LIB_CORE, MAJOR_CORE, MAJOR_ADV);
        assertThat(resolved.leaves()).doesNotContain(LIB_CAREER);
    }

    @Test
    void trackCodes_areNeitherLeavesNorReferenceItemsOfBaseRequirements() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(LIB_TOTAL, 30);
        credits.put(MAJOR_TOTAL, 63);
        credits.put(DEEP_CORE, 12);
        credits.put(DEEP_ADV, 12);
        credits.put(DEEP_TOTAL, 24);
        credits.put(MINOR, 21);
        credits.put(DOUBLE_CORE, 24);
        credits.put(DOUBLE_ADV, 18);
        credits.put(DOUBLE_TOTAL, 42);
        credits.put(TEACHING, 22);

        ResolvedRequirements resolved = CurriculumLeafResolver.resolveLeaves(curriculum(credits));

        assertThat(resolved.leaves()).containsExactly(LIB_TOTAL, MAJOR_TOTAL);
        assertThat(resolved.referenceItems()).isEmpty();
    }

    @Test
    void resolveTrackLeaves_splitTrack_prefersCoreAndAdvOverTotal() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(DEEP_CORE, 12);
        credits.put(DEEP_ADV, 12);
        credits.put(DEEP_TOTAL, 24);

        List<RequirementCode> leaves = CurriculumLeafResolver.resolveTrackLeaves(curriculum(credits), Track.DEEP);

        assertThat(leaves).containsExactly(DEEP_CORE, DEEP_ADV);
    }

    @Test
    void resolveTrackLeaves_totalOnlyTrack_usesTotalAsLeaf() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(DEEP_TOTAL, 24);

        List<RequirementCode> leaves = CurriculumLeafResolver.resolveTrackLeaves(curriculum(credits), Track.DEEP);

        assertThat(leaves).containsExactly(DEEP_TOTAL);
    }

    @Test
    void resolveTrackLeaves_noValueForTrack_isEmpty() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(LIB_TOTAL, 30);

        assertThat(CurriculumLeafResolver.resolveTrackLeaves(curriculum(credits), Track.MINOR)).isEmpty();
        assertThat(CurriculumLeafResolver.resolveTrackLeaves(curriculum(credits), Track.DOUBLE)).isEmpty();
        assertThat(CurriculumLeafResolver.resolveTrackLeaves(curriculum(credits), Track.TEACHING)).isEmpty();
    }

    @Test
    void resolveTrackLeaves_teaching_usesTeachingAsLeafWhenPresent() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(TEACHING, 22);

        List<RequirementCode> leaves = CurriculumLeafResolver.resolveTrackLeaves(curriculum(credits), Track.TEACHING);

        assertThat(leaves).containsExactly(TEACHING);
    }

    @Test
    void resolveAvailableTracks_onlyIncludesTracksWithValues() {
        Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
        credits.put(DEEP_TOTAL, 24);
        credits.put(MINOR, 21);
        credits.put(TEACHING, 22);

        Map<Track, List<RequirementCode>> available = CurriculumLeafResolver.resolveAvailableTracks(curriculum(credits));

        assertThat(available).containsOnlyKeys(Track.DEEP, Track.MINOR, Track.TEACHING);
        assertThat(available.get(Track.DEEP)).containsExactly(DEEP_TOTAL);
        assertThat(available.get(Track.MINOR)).containsExactly(MINOR);
        assertThat(available.get(Track.TEACHING)).containsExactly(TEACHING);
    }
}
