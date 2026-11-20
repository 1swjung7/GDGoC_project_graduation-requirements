package com.example.graduation_guide.track;

import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import com.example.graduation_guide.curriculum.Curriculum;
import com.example.graduation_guide.curriculum.CurriculumLeafResolver;
import com.example.graduation_guide.curriculum.CurriculumRepository;
import com.example.graduation_guide.curriculum.RequirementCode;
import com.example.graduation_guide.curriculum.SupportedYears;
import com.example.graduation_guide.curriculum.Track;
import com.example.graduation_guide.track.dto.TrackItemDto;
import com.example.graduation_guide.track.dto.TrackResponseDto;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

@Service
public class TrackService {

    private final CurriculumRepository curriculumRepository;

    public TrackService(CurriculumRepository curriculumRepository) {
        this.curriculumRepository = curriculumRepository;
    }

    public List<TrackResponseDto> getTracks(int year, String college, String department) {
        SupportedYears.validate(year);
        String normalizedDepartment = department == null ? "" : department;

        Curriculum curriculum = curriculumRepository.find(year, college, normalizedDepartment)
                .orElseThrow(() -> new ApiException(ErrorCode.NOT_FOUND,
                        "해당 입학년도·단과대·학과의 졸업요건을 찾을 수 없습니다. year=%d, college=%s, department=%s"
                                .formatted(year, college, normalizedDepartment)));

        Map<Track, List<RequirementCode>> available = CurriculumLeafResolver.resolveAvailableTracks(curriculum);

        return available.entrySet().stream()
                .map(entry -> toResponseDto(curriculum, entry.getKey(), entry.getValue()))
                .toList();
    }

    private TrackResponseDto toResponseDto(Curriculum curriculum, Track track, List<RequirementCode> leaves) {
        List<TrackItemDto> items = leaves.stream()
                .map(code -> new TrackItemDto(code, code.label(), curriculum.credits().get(code)))
                .toList();
        return new TrackResponseDto(track, track.label(), items);
    }
}
