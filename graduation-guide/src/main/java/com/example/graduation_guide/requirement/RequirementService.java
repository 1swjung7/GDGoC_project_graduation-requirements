package com.example.graduation_guide.requirement;

import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import com.example.graduation_guide.common.SourceDto;
import com.example.graduation_guide.curriculum.Curriculum;
import com.example.graduation_guide.curriculum.CurriculumLeafResolver;
import com.example.graduation_guide.curriculum.CurriculumRepository;
import com.example.graduation_guide.curriculum.RequirementCode;
import com.example.graduation_guide.curriculum.ResolvedRequirements;
import com.example.graduation_guide.curriculum.SupportedYears;
import com.example.graduation_guide.requirement.dto.CollegeDto;
import com.example.graduation_guide.requirement.dto.InputFieldDto;
import com.example.graduation_guide.requirement.dto.ReferenceItemDto;
import com.example.graduation_guide.requirement.dto.RequirementsResponse;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class RequirementService {

    private final CurriculumRepository curriculumRepository;

    public RequirementService(CurriculumRepository curriculumRepository) {
        this.curriculumRepository = curriculumRepository;
    }

    public List<Integer> getYears() {
        return curriculumRepository.findSupportedYears();
    }

    public List<CollegeDto> getColleges(int year) {
        SupportedYears.validate(year);
        return curriculumRepository.findColleges(year).stream()
                .map(name -> new CollegeDto(name, !curriculumRepository.findDepartments(year, name).isEmpty()))
                .toList();
    }

    public List<String> getDepartments(int year, String college) {
        SupportedYears.validate(year);
        if (!curriculumRepository.findColleges(year).contains(college)) {
            throw new ApiException(ErrorCode.NOT_FOUND,
                    "해당 입학년도에 존재하지 않는 단과대입니다. year=%d, college=%s".formatted(year, college));
        }
        return curriculumRepository.findDepartments(year, college);
    }

    public RequirementsResponse getRequirements(int year, String college, String department) {
        SupportedYears.validate(year);
        String normalizedDepartment = department == null ? "" : department;

        Curriculum curriculum = curriculumRepository.find(year, college, normalizedDepartment)
                .orElseThrow(() -> new ApiException(ErrorCode.NOT_FOUND,
                        "해당 입학년도·단과대·학과의 졸업요건을 찾을 수 없습니다. year=%d, college=%s, department=%s"
                                .formatted(year, college, normalizedDepartment)));

        ResolvedRequirements resolved = CurriculumLeafResolver.resolveLeaves(curriculum);

        List<InputFieldDto> inputFields = resolved.leaves().stream()
                .map(code -> new InputFieldDto(code, code.label(), curriculum.credits().get(code)))
                .toList();

        List<ReferenceItemDto> referenceItems = resolved.referenceItems().stream()
                .map(code -> new ReferenceItemDto(code, code.label(), curriculum.credits().get(code)))
                .toList();

        SourceDto source = SourceDto.from(curriculumRepository.findSource(year).orElse(null));
        String notes = curriculum.note().isBlank() ? null : curriculum.note();

        return new RequirementsResponse(
                year,
                curriculum.college(),
                curriculum.department(),
                curriculum.totalCredits(),
                inputFields,
                referenceItems,
                notes,
                source
        );
    }
}
