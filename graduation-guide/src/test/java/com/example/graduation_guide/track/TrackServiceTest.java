package com.example.graduation_guide.track;

import com.example.graduation_guide.curriculum.CsvCurriculumRepository;
import com.example.graduation_guide.curriculum.RequirementCode;
import com.example.graduation_guide.curriculum.Track;
import com.example.graduation_guide.track.dto.TrackResponseDto;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class TrackServiceTest {

    private TrackService service;

    @BeforeEach
    void setUp() {
        service = new TrackService(new CsvCurriculumRepository());
    }

    @Test
    void computerScience2023_hasAllThreeTracks() {
        List<TrackResponseDto> tracks = service.getTracks(2023, "지식서비스공과대학", "컴퓨터공학과");

        assertThat(tracks).extracting(TrackResponseDto::track)
                .containsExactly(Track.DEEP, Track.MINOR, Track.DOUBLE);
    }

    @Test
    void education2023_hasNoMinorTrack_butHasTeachingTrack() {
        List<TrackResponseDto> tracks = service.getTracks(2023, "사범대학", "");

        assertThat(tracks).extracting(TrackResponseDto::track)
                .containsExactly(Track.DEEP, Track.DOUBLE, Track.TEACHING);
    }

    @Test
    void nursing2023_hasNoTracks() {
        List<TrackResponseDto> tracks = service.getTracks(2023, "간호대학", "간호학과");

        assertThat(tracks).isEmpty();
    }

    @Test
    void chemistryEnergy2023_deepTrackHasSingleTotalItem() {
        List<TrackResponseDto> tracks = service.getTracks(2023, "자연과학대학", "화학·에너지융합학부");

        TrackResponseDto deep = tracks.stream()
                .filter(t -> t.track() == Track.DEEP)
                .findFirst().orElseThrow();

        assertThat(deep.items()).hasSize(1);
        assertThat(deep.items().get(0).code()).isEqualTo(RequirementCode.DEEP_TOTAL);
    }
}
