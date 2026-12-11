package com.example.graduation_guide.requirement;

import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import com.example.graduation_guide.curriculum.CsvCurriculumRepository;
import com.example.graduation_guide.curriculum.RequirementCode;
import com.example.graduation_guide.requirement.dto.CollegeDto;
import com.example.graduation_guide.requirement.dto.InputFieldDto;
import com.example.graduation_guide.requirement.dto.RequirementsResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class RequirementServiceTest {

    private RequirementService service;

    @BeforeEach
    void setUp() {
        service = new RequirementService(new CsvCurriculumRepository());
    }

    @Test
    void splitDepartment_computerScience2023_hasCoreAndAdvLeaves_totalAsReference() {
        RequirementsResponse response = service.getRequirements(2023, "지식서비스공과대학", "컴퓨터공학과");

        List<RequirementCode> leafCodes = response.inputFields().stream().map(InputFieldDto::code).toList();
        assertThat(leafCodes).containsExactly(
                RequirementCode.LIB_COMMON, RequirementCode.LIB_CORE, RequirementCode.LIB_CAREER,
                RequirementCode.MAJOR_CORE, RequirementCode.MAJOR_ADV);
        assertThat(response.referenceItems())
                .anyMatch(item -> item.code() == RequirementCode.MAJOR_TOTAL);
    }

    @Test
    void integratedDepartment_nursing2023_hasMajorTotalLeaf_withCareerCredit() {
        RequirementsResponse response = service.getRequirements(2023, "간호대학", "간호학과");

        List<RequirementCode> leafCodes = response.inputFields().stream().map(InputFieldDto::code).toList();
        assertThat(leafCodes).contains(RequirementCode.MAJOR_TOTAL, RequirementCode.LIB_CAREER);
        assertThat(leafCodes).doesNotContain(RequirementCode.MAJOR_CORE, RequirementCode.MAJOR_ADV);

        int careerRequired = response.inputFields().stream()
                .filter(f -> f.code() == RequirementCode.LIB_CAREER)
                .findFirst().orElseThrow().required();
        assertThat(careerRequired).isEqualTo(1);
    }

    @Test
    void noLibDetail_internationalStudies2025_leavesAreTotalsOnly() {
        RequirementsResponse response = service.getRequirements(2025, "창의융합대학", "국제학부");

        List<RequirementCode> leafCodes = response.inputFields().stream().map(InputFieldDto::code).toList();
        assertThat(leafCodes).containsExactly(RequirementCode.LIB_TOTAL, RequirementCode.MAJOR_TOTAL);
        assertThat(response.totalCredits()).isEqualTo(120);
    }

    @Test
    void noCareerColumn_education2023_libLeavesExcludeCareer() {
        RequirementsResponse response = service.getRequirements(2023, "사범대학", "");

        List<RequirementCode> leafCodes = response.inputFields().stream().map(InputFieldDto::code).toList();
        assertThat(leafCodes).contains(RequirementCode.LIB_COMMON, RequirementCode.LIB_CORE);
        assertThat(leafCodes).doesNotContain(RequirementCode.LIB_CAREER);
    }

    @Test
    void collegeWithoutDepartments_humanities2023_hasEmptyDepartmentList_andRequirementsWithoutDepartment() {
        List<String> departments = service.getDepartments(2023, "인문과학대학");
        assertThat(departments).isEmpty();

        RequirementsResponse response = service.getRequirements(2023, "인문과학대학", "");
        assertThat(response.department()).isEmpty();
        assertThat(response.inputFields()).isNotEmpty();
    }

    @Test
    void outOfRangeYear_throwsInvalidYear() {
        assertThatThrownBy(() -> service.getColleges(2026))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_YEAR);
    }

    @Test
    void unknownCollegeOrDepartment_throwsNotFound() {
        assertThatThrownBy(() -> service.getRequirements(2023, "존재하지않는대학", ""))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.NOT_FOUND);
    }

    @Test
    void getYears_returnsSupportedYearsAscending() {
        assertThat(service.getYears()).containsExactly(2021, 2022, 2023, 2024, 2025);
    }

    @Test
    void getColleges_hasDepartmentsReflectsWhetherDepartmentRowsExist() {
        List<CollegeDto> colleges2023 = service.getColleges(2023);

        assertThat(colleges2023)
                .filteredOn(c -> c.name().equals("인문과학대학"))
                .singleElement()
                .extracting(CollegeDto::hasDepartments).isEqualTo(false);
        assertThat(colleges2023)
                .filteredOn(c -> c.name().equals("지식서비스공과대학"))
                .singleElement()
                .extracting(CollegeDto::hasDepartments).isEqualTo(true);
    }

    @Test
    void getDepartments_unknownCollege_throwsNotFound() {
        assertThatThrownBy(() -> service.getDepartments(2023, "존재하지않는대학"))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.NOT_FOUND);
    }

    @Test
    void getRequirements_referenceItemsExcludeTrackCodes() {
        RequirementsResponse response = service.getRequirements(2023, "지식서비스공과대학", "컴퓨터공학과");

        List<RequirementCode> referenceCodes = response.referenceItems().stream()
                .map(com.example.graduation_guide.requirement.dto.ReferenceItemDto::code)
                .toList();

        assertThat(referenceCodes).doesNotContain(
                RequirementCode.DEEP_CORE, RequirementCode.DEEP_ADV, RequirementCode.DEEP_TOTAL,
                RequirementCode.MINOR,
                RequirementCode.DOUBLE_CORE, RequirementCode.DOUBLE_ADV, RequirementCode.DOUBLE_TOTAL,
                RequirementCode.TEACHING);
        assertThat(referenceCodes).contains(RequirementCode.MAJOR_TOTAL);

        RequirementsResponse humanities = service.getRequirements(2023, "인문과학대학", "");
        assertThat(humanities.referenceItems().stream()
                .map(com.example.graduation_guide.requirement.dto.ReferenceItemDto::code))
                .doesNotContain(RequirementCode.TEACHING);
    }

    @Test
    void getRequirements_blankNote_isReportedAsNull() {
        RequirementsResponse response = service.getRequirements(2023, "지식서비스공과대학", "컴퓨터공학과");

        assertThat(response.notes()).isNull();
    }
}
