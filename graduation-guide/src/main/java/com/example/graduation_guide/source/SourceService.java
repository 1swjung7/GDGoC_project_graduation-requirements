package com.example.graduation_guide.source;

import com.example.graduation_guide.curriculum.CurriculumRepository;
import com.example.graduation_guide.curriculum.RequirementCode;
import com.example.graduation_guide.curriculum.SupportedYears;
import com.example.graduation_guide.source.dto.CodeDto;
import com.example.graduation_guide.source.dto.SourceDocumentDto;
import org.springframework.stereotype.Service;

import java.util.Arrays;
import java.util.List;

@Service
public class SourceService {

    private final CurriculumRepository curriculumRepository;

    public SourceService(CurriculumRepository curriculumRepository) {
        this.curriculumRepository = curriculumRepository;
    }

    public List<SourceDocumentDto> getSources(int year) {
        SupportedYears.validate(year);
        return curriculumRepository.findSources(year).stream()
                .map(SourceDocumentDto::from)
                .toList();
    }

    public List<CodeDto> getCodes() {
        return Arrays.stream(RequirementCode.values())
                .map(CodeDto::from)
                .toList();
    }
}
