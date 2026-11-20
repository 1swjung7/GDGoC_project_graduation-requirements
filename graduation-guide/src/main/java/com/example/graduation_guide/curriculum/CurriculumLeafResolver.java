package com.example.graduation_guide.curriculum;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static com.example.graduation_guide.curriculum.RequirementCode.*;

/**
 * 학과 행에 입력된 코드 중 어느 것이 판정 대상("리프")이고, 어느 것이 참고용("합계"/조회 전용)인지 결정한다.
 * 교양·전공처럼 핵심/심화로 나뉜 학과와, 계(TOTAL)만 있는 학과를 같은 규칙으로 다루기 위한 로직이다.
 * DEEP_*, MINOR, DOUBLE_*는 기본 요건의 리프도 참고 항목도 아니며, 이수 유형을 선택했을 때만
 * {@link #resolveTrackLeaves}를 통해 판정 대상이 된다.
 */
public final class CurriculumLeafResolver {

    private static final List<RequirementCode> REFERENCE_ONLY_CODES = List.of(TEACHING);

    private CurriculumLeafResolver() {
    }

    public static ResolvedRequirements resolveLeaves(Curriculum curriculum) {
        Map<RequirementCode, Integer> credits = curriculum.credits();
        List<RequirementCode> leaves = new ArrayList<>();
        List<RequirementCode> reference = new ArrayList<>();

        boolean libSplit = credits.containsKey(LIB_COMMON) || credits.containsKey(LIB_CORE) || credits.containsKey(LIB_CAREER);
        if (libSplit) {
            if (credits.containsKey(LIB_COMMON)) leaves.add(LIB_COMMON);
            if (credits.containsKey(LIB_CORE)) leaves.add(LIB_CORE);
            if (credits.containsKey(LIB_CAREER)) leaves.add(LIB_CAREER);
            if (credits.containsKey(LIB_TOTAL)) reference.add(LIB_TOTAL);
        } else if (credits.containsKey(LIB_TOTAL)) {
            leaves.add(LIB_TOTAL);
        }

        boolean majorSplit = credits.containsKey(MAJOR_CORE) || credits.containsKey(MAJOR_ADV);
        if (majorSplit) {
            if (credits.containsKey(MAJOR_CORE)) leaves.add(MAJOR_CORE);
            if (credits.containsKey(MAJOR_ADV)) leaves.add(MAJOR_ADV);
            if (credits.containsKey(MAJOR_TOTAL)) reference.add(MAJOR_TOTAL);
        } else if (credits.containsKey(MAJOR_TOTAL)) {
            leaves.add(MAJOR_TOTAL);
        }

        for (RequirementCode code : REFERENCE_ONLY_CODES) {
            if (credits.containsKey(code)) {
                reference.add(code);
            }
        }

        return new ResolvedRequirements(leaves, reference);
    }

    /**
     * 이수 유형(track)별 판정 대상 리프를 결정한다. core/adv 중 하나라도 있으면 있는 것들을 리프로,
     * 없고 total만 있으면 total을 리프로 삼는다. 학과 행에 해당 유형의 값이 전혀 없으면 빈 리스트를 반환한다.
     */
    public static List<RequirementCode> resolveTrackLeaves(Curriculum curriculum, Track track) {
        return switch (track) {
            case DEEP -> resolveSplitOrTotal(curriculum, DEEP_CORE, DEEP_ADV, DEEP_TOTAL);
            case MINOR -> curriculum.credits().containsKey(MINOR) ? List.of(MINOR) : List.of();
            case DOUBLE -> resolveSplitOrTotal(curriculum, DOUBLE_CORE, DOUBLE_ADV, DOUBLE_TOTAL);
        };
    }

    /**
     * 학과에서 실제로 선택 가능한(값이 하나라도 있는) 이수 유형만 Track.values() 순서로 모은다.
     */
    public static Map<Track, List<RequirementCode>> resolveAvailableTracks(Curriculum curriculum) {
        Map<Track, List<RequirementCode>> available = new LinkedHashMap<>();
        for (Track track : Track.values()) {
            List<RequirementCode> leaves = resolveTrackLeaves(curriculum, track);
            if (!leaves.isEmpty()) {
                available.put(track, leaves);
            }
        }
        return available;
    }

    private static List<RequirementCode> resolveSplitOrTotal(Curriculum curriculum, RequirementCode core,
                                                               RequirementCode adv, RequirementCode total) {
        Map<RequirementCode, Integer> credits = curriculum.credits();
        List<RequirementCode> leaves = new ArrayList<>();
        if (credits.containsKey(core) || credits.containsKey(adv)) {
            if (credits.containsKey(core)) leaves.add(core);
            if (credits.containsKey(adv)) leaves.add(adv);
        } else if (credits.containsKey(total)) {
            leaves.add(total);
        }
        return leaves;
    }
}
