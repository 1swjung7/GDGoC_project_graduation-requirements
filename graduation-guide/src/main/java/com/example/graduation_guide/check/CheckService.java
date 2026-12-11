package com.example.graduation_guide.check;

import com.example.graduation_guide.check.dto.CheckRequest;
import com.example.graduation_guide.check.dto.CheckResponse;
import com.example.graduation_guide.check.dto.ItemResultDto;
import com.example.graduation_guide.check.dto.TotalResultDto;
import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import com.example.graduation_guide.common.SourceDto;
import com.example.graduation_guide.curriculum.Curriculum;
import com.example.graduation_guide.curriculum.CurriculumLeafResolver;
import com.example.graduation_guide.curriculum.CurriculumRepository;
import com.example.graduation_guide.curriculum.RequirementCode;
import com.example.graduation_guide.curriculum.ResolvedRequirements;
import com.example.graduation_guide.curriculum.SupportedYears;
import com.example.graduation_guide.curriculum.Track;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Service
public class CheckService {

    private static final String BASE_NOTICE =
            "항목별 기준으로 판정하며 초과 학점은 다른 항목으로 이월되지 않습니다. 최종 확인은 학교 공식 안내를 따르세요.";
    private static final String NO_TRACK_NOTICE =
            "전공심화·부전공·복수전공·교직이수 요건은 반영되지 않았습니다.";

    private final CurriculumRepository curriculumRepository;

    public CheckService(CurriculumRepository curriculumRepository) {
        this.curriculumRepository = curriculumRepository;
    }

    public CheckResponse check(CheckRequest request) {
        if (request.year() == null) {
            throw new ApiException(ErrorCode.INVALID_INPUT, "year는 필수입니다.");
        }
        int year = request.year();
        SupportedYears.validate(year);

        String department = request.department() == null ? "" : request.department();

        Curriculum curriculum = curriculumRepository.find(year, request.college(), department)
                .orElseThrow(() -> new ApiException(ErrorCode.NOT_FOUND,
                        "해당 입학년도·단과대·학과의 졸업요건을 찾을 수 없습니다. year=%d, college=%s, department=%s"
                                .formatted(year, request.college(), department)));

        if (request.totalCredits() == null) {
            throw new ApiException(ErrorCode.INVALID_INPUT, "totalCredits는 필수입니다.");
        }
        int totalCreditsCompleted = request.totalCredits();
        if (totalCreditsCompleted < 0) {
            throw new ApiException(ErrorCode.INVALID_INPUT, "totalCredits는 음수일 수 없습니다.");
        }

        Map<Track, List<RequirementCode>> availableTracks = CurriculumLeafResolver.resolveAvailableTracks(curriculum);
        Track track = parseTrack(request.track(), availableTracks);
        List<RequirementCode> trackLeaves = track == null ? List.of() : availableTracks.get(track);

        ResolvedRequirements resolved = CurriculumLeafResolver.resolveLeaves(curriculum);

        Set<RequirementCode> allowedLeaves = new LinkedHashSet<>(resolved.leaves());
        allowedLeaves.addAll(trackLeaves);

        Map<RequirementCode, Integer> completed = parseCompleted(request.completed(), allowedLeaves);

        int completedSum = completed.values().stream().mapToInt(Integer::intValue).sum();
        if (completedSum > totalCreditsCompleted) {
            throw new ApiException(ErrorCode.INVALID_INPUT,
                    "입력한 항목별 이수 학점의 합(%d)이 totalCredits(%d)보다 큽니다."
                            .formatted(completedSum, totalCreditsCompleted));
        }

        List<ItemResultDto> results = new ArrayList<>();
        boolean allLeafMet = true;
        for (RequirementCode leaf : resolved.leaves()) {
            allLeafMet &= addResult(results, curriculum, leaf, completed);
        }
        for (RequirementCode leaf : trackLeaves) {
            allLeafMet &= addResult(results, curriculum, leaf, completed);
        }

        int totalRequired = curriculum.totalCredits();
        int totalShortage = Math.max(0, totalRequired - totalCreditsCompleted);
        boolean totalMet = totalShortage == 0;
        TotalResultDto total = new TotalResultDto(totalRequired, totalCreditsCompleted, totalShortage, totalMet);

        boolean overallMet = allLeafMet && totalMet;

        SourceDto source = SourceDto.from(curriculumRepository.findSource(year).orElse(null));
        String notice = track == null ? BASE_NOTICE + " " + NO_TRACK_NOTICE : BASE_NOTICE;

        return new CheckResponse(track == null ? null : track.name(), results, total, overallMet, source, notice);
    }

    private boolean addResult(List<ItemResultDto> results, Curriculum curriculum, RequirementCode leaf,
                               Map<RequirementCode, Integer> completed) {
        int required = curriculum.credits().get(leaf);
        int done = completed.getOrDefault(leaf, 0);
        int shortage = Math.max(0, required - done);
        boolean met = shortage == 0;
        results.add(new ItemResultDto(leaf, leaf.label(), required, done, shortage, met));
        return met;
    }

    /**
     * track 요청값을 정규화한다. null/빈 문자열/"NONE"은 미선택으로 취급하고,
     * 그 외 값은 Track enum 이름이어야 하며 해당 학과에서 선택 가능한 유형이어야 한다.
     */
    private Track parseTrack(String rawTrack, Map<Track, List<RequirementCode>> availableTracks) {
        if (rawTrack == null || rawTrack.isBlank() || rawTrack.equals("NONE")) {
            return null;
        }
        Track track;
        try {
            track = Track.valueOf(rawTrack);
        } catch (IllegalArgumentException e) {
            throw new ApiException(ErrorCode.INVALID_INPUT, "알 수 없는 이수 유형입니다: " + rawTrack);
        }
        if (!availableTracks.containsKey(track)) {
            throw new ApiException(ErrorCode.INVALID_INPUT, "이 학과에서 선택할 수 없는 이수 유형입니다: " + track);
        }
        return track;
    }

    private Map<RequirementCode, Integer> parseCompleted(Map<String, Integer> raw, Set<RequirementCode> allowedLeaves) {
        if (raw == null || raw.isEmpty()) {
            return Map.of();
        }

        Map<RequirementCode, Integer> completed = new LinkedHashMap<>();
        List<String> unknownCodes = new ArrayList<>();
        List<String> notAllowedCodes = new ArrayList<>();
        List<String> negativeCodes = new ArrayList<>();

        for (Map.Entry<String, Integer> entry : raw.entrySet()) {
            RequirementCode code;
            try {
                code = RequirementCode.valueOf(entry.getKey());
            } catch (IllegalArgumentException e) {
                unknownCodes.add(entry.getKey());
                continue;
            }
            if (!allowedLeaves.contains(code)) {
                notAllowedCodes.add(entry.getKey());
                continue;
            }
            Integer value = entry.getValue();
            if (value == null || value < 0) {
                negativeCodes.add(entry.getKey());
                continue;
            }
            completed.put(code, value);
        }

        if (!unknownCodes.isEmpty() || !notAllowedCodes.isEmpty() || !negativeCodes.isEmpty()) {
            StringBuilder message = new StringBuilder("completed 입력값이 올바르지 않습니다.");
            if (!unknownCodes.isEmpty()) {
                message.append(" 알 수 없는 코드: ").append(String.join(", ", unknownCodes)).append(".");
            }
            if (!notAllowedCodes.isEmpty()) {
                message.append(" 이 학과(선택한 이수 유형 포함)의 판정 대상이 아닌 코드: ")
                        .append(String.join(", ", notAllowedCodes)).append(".");
            }
            if (!negativeCodes.isEmpty()) {
                message.append(" 음수이거나 값이 없는 코드: ").append(String.join(", ", negativeCodes)).append(".");
            }
            throw new ApiException(ErrorCode.INVALID_INPUT, message.toString());
        }

        return completed;
    }
}
